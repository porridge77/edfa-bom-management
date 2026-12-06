import copy
from collections import defaultdict
from decimal import Decimal
import json
from pathlib import Path
import unittest

from bom_manager.demo import build_demo
from bom_manager.engine import Engine, TABLES

ROOT = Path(__file__).resolve().parents[1]


class EngineTests(unittest.TestCase):
    def setUp(self):
        self.config = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))
        self.rules = json.loads((ROOT / "rules.json").read_text(encoding="utf-8"))
        demo = build_demo()
        self.data = {table: [] for table in TABLES}
        self.data["materials"] = [copy.deepcopy(m) for m in demo["materials"] if m["material_id"] in {"EDFA-20", "PUMP-300"}]
        for m in self.data["materials"]:
            m["safety_stock_qty"] = 0
        self.data["boms"] = [copy.deepcopy(demo["boms"][0])]
        self.data["bom_lines"] = [dict(line_id="L1", bom_id="B20-B", position=10, component_id="PUMP-300", component_revision="A", qty_per=1, uom="EA", scrap_rate=0)]
        self.data["production_orders"] = [dict(order_id="W1", material_id="EDFA-20", revision="B", quantity=10, due_date="2026-12-15", priority=1, status="RELEASED", customer="Test")]
        self.data["inventory"] = [dict(lot_id="LOT1", material_id="PUMP-300", revision="A", quantity=5, uom="EA", status="AVAILABLE", warehouse="Test", received_date="2026-12-01")]

    def run_data(self, data=None):
        return Engine(self.data if data is None else data, self.config, self.rules).run()

    def add_po(self, eta="2026-12-15", status="CONFIRMED", qty=5):
        self.data["purchase_orders"].append(dict(po_line_id="P1", material_id="PUMP-300", revision="A", ordered_qty=qty,
            received_qty=0, cancelled_qty=0, expected_date=eta, status=status, uom="EA", supplier="Test"))

    def second_order(self, due="2026-12-18", priority=2):
        self.data["production_orders"].append(dict(self.data["production_orders"][0], order_id="W2", due_date=due, priority=priority))

    def test_basic_independent_net_requirement(self):
        r = self.run_data()
        self.assertEqual(r["metadata"]["planning_status"], "COMPLETE")
        self.assertEqual(r["net_shortages"][0]["shortage_qty"], 5)
        self.assertEqual(r["net_shortages"][0]["gross_qty"], 10)

    def test_demo_hand_calculated_pumps(self):
        r = self.run_data(build_demo())
        rows = {(x["order_id"], x["material_id"]): x for x in r["net_shortages"]}
        # WO1: 40 - 3 finished = 37; 37 - 5 optical assemblies = 32 pumps.
        # Available 25 - external reserve 5 - safety 2 = 18; on-time PO 12-2=10.
        self.assertEqual(rows[("WO-001", "PUMP-300")]["gross_qty"], 32)
        self.assertEqual(rows[("WO-001", "PUMP-300")]["shortage_qty"], 4)
        # WO2: 25 pumps - (8 on hand - safety 1) = 18; late 20 are excluded.
        self.assertEqual(rows[("WO-002", "PUMP-500")]["shortage_qty"], 18)
        self.assertEqual(rows[("WO-002", "PUMP-500")]["late_po_qty"], 20)
        self.assertEqual(r["summary"]["planned_orders"], 2)
        self.assertEqual(r["summary"]["blocked_orders"], 2)
        self.assertEqual(r["summary"]["pending_approvals"], 3)
        self.assertEqual(r["summary"]["overdue_approvals"], 1)
        self.assertTrue(all(r[key] for key in ("structure_errors", "version_conflicts", "net_shortages", "pending_approvals")))

    def test_mass_balance_and_no_double_allocation(self):
        data = build_demo()
        r = self.run_data(data)
        for row in r["mrp_details"]:
            self.assertAlmostEqual(row["gross_qty"], row["reserved_qty"] + row["inventory_qty"] + row["po_qty"] + row["net_qty"], places=5)
        used = defaultdict(Decimal)
        for entry in r["supply_ledger"]:
            used[(entry["source_type"], entry["source_id"])] += Decimal(str(entry["quantity"]))
            self.assertLessEqual(entry["available_date"], entry["due_date"])
        for row in r["supply_snapshot"]:
            self.assertLessEqual(used[("INVENTORY", row["lot_id"])], Decimal(str(row["free_qty"])))
        for p in data["purchase_orders"]:
            self.assertLessEqual(used[("PO", p["po_line_id"])], Decimal(str(p["ordered_qty"] - p["received_qty"] - p["cancelled_qty"])))
        for a in data["allocations"]:
            self.assertLessEqual(used[("RESERVED", a["allocation_id"])], Decimal(str(a["quantity"])))
        self.assertTrue({x["order_id"] for x in r["supply_ledger"]}.isdisjoint({"WO-003", "WO-004"}))

    def test_broken_order_consumes_no_supply(self):
        self.second_order()
        self.data["production_orders"][0]["revision"] = "Z"
        r = self.run_data()
        self.assertEqual(r["net_shortages"][0]["order_id"], "W2")
        self.assertEqual(r["net_shortages"][0]["shortage_qty"], 5)
        self.assertFalse(any(x["order_id"] == "W1" for x in r["supply_ledger"]))

    def test_later_order_cannot_reuse_earlier_supply(self):
        self.second_order()
        r = self.run_data()
        self.assertEqual([x["shortage_qty"] for x in r["net_shortages"]], [5, 10])

    def test_priority_precedes_due_date(self):
        self.second_order(due="2026-12-12", priority=2)
        r = self.run_data()
        self.assertEqual(r["supply_ledger"][0]["order_id"], "W1")

    def test_own_reservation_is_protected(self):
        self.second_order()
        self.data["allocations"] = [dict(allocation_id="A1", lot_id="LOT1", order_id="W2", quantity=3, status="ACTIVE")]
        r = self.run_data()
        self.assertEqual([x["shortage_qty"] for x in r["net_shortages"]], [8, 7])
        w2 = next(x for x in r["net_shortages"] if x["order_id"] == "W2")
        self.assertEqual(w2["reserved_qty"], 3)

    def test_safety_is_protected_once_across_lots(self):
        self.data["materials"][1]["safety_stock_qty"] = 2
        self.data["inventory"].append(dict(self.data["inventory"][0], lot_id="LOT2", quantity=3))
        r = self.run_data()
        self.assertEqual(sum(x["safety_protected_qty"] for x in r["supply_snapshot"]), 2)
        self.assertEqual(r["net_shortages"][0]["shortage_qty"], 4)

    def test_over_reserved_lot_is_quarantined(self):
        self.data["allocations"] = [dict(allocation_id="A1", lot_id="LOT1", order_id="EXT-X", quantity=6, status="ACTIVE")]
        r = self.run_data()
        self.assertEqual(r["net_shortages"][0]["shortage_qty"], 10)
        self.assertTrue(any(x["rule_id"] == "S007" for x in r["structure_errors"]))

    def test_po_due_date_is_inclusive(self):
        self.add_po()
        self.assertEqual(self.run_data()["net_shortages"], [])

    def test_late_po_is_excluded_and_explained(self):
        self.add_po(eta="2026-12-16")
        row = self.run_data()["net_shortages"][0]
        self.assertEqual(row["shortage_qty"], 5)
        self.assertEqual(row["late_po_qty"], 5)

    def test_overdue_unreceived_po_not_assumed_available(self):
        self.add_po(eta="2026-12-05")
        r = self.run_data()
        self.assertEqual(r["net_shortages"][0]["shortage_qty"], 5)
        self.assertTrue(any(x["source_id"] == "P1" for x in r["excluded_supply"]))

    def test_pending_cancelled_and_closed_pos_are_excluded(self):
        for status in ("PENDING_APPROVAL", "CANCELLED", "CLOSED"):
            with self.subTest(status=status):
                self.data["purchase_orders"] = []
                self.add_po(status=status)
                self.assertEqual(self.run_data()["net_shortages"][0]["shortage_qty"], 5)

    def test_partially_received_po_uses_only_balance(self):
        self.add_po(qty=7)
        self.data["purchase_orders"][0].update(received_qty=3, cancelled_qty=1)
        self.assertEqual(self.run_data()["net_shortages"][0]["shortage_qty"], 2)

    def test_version_mismatch_stock_excluded(self):
        self.data["inventory"][0]["revision"] = "Z"
        r = self.run_data()
        self.assertEqual(r["net_shortages"][0]["shortage_qty"], 10)
        self.assertTrue(any(x["rule_id"] == "V004" for x in r["version_conflicts"]))

    def test_held_future_and_blocked_inventory_excluded(self):
        for status, received in [("QUALITY_HOLD", "2026-12-01"), ("BLOCKED", "2026-12-01"), ("AVAILABLE", "2026-12-07")]:
            with self.subTest(status=status, received=received):
                self.data["inventory"][0].update(status=status, received_date=received)
                self.assertEqual(self.run_data()["net_shortages"][0]["shortage_qty"], 10)

    def test_finished_stock_nets_before_explosion(self):
        self.data["inventory"].append(dict(lot_id="FG", material_id="EDFA-20", revision="B", quantity=4, uom="EA", status="AVAILABLE", warehouse="Test", received_date="2026-12-01"))
        r = self.run_data()
        self.assertEqual(r["net_shortages"][0]["gross_qty"], 6)
        self.assertEqual(r["net_shortages"][0]["shortage_qty"], 1)

    def test_released_overlap_blocks_order(self):
        self.data["boms"].append(dict(self.data["boms"][0], bom_id="B2"))
        self.data["bom_lines"].append(dict(self.data["bom_lines"][0], line_id="L2", bom_id="B2"))
        r = self.run_data()
        self.assertEqual(r["summary"]["blocked_orders"], 1)
        self.assertEqual(r["supply_ledger"], [])
        self.assertTrue(any(x["rule_id"] == "V001" for x in r["version_conflicts"]))

    def test_effective_interval_boundary(self):
        self.data["boms"][0]["effective_to"] = "2026-12-15"
        self.assertEqual(self.run_data()["summary"]["planned_orders"], 1)
        self.data["boms"][0]["effective_to"] = "2026-12-14"
        self.assertEqual(self.run_data()["summary"]["blocked_orders"], 1)

    def test_indirect_cycle_detected(self):
        self.data["materials"][1]["make_buy"] = "MAKE"
        self.data["boms"].append(dict(self.data["boms"][0], bom_id="B2", material_id="PUMP-300", revision="A"))
        self.data["bom_lines"].append(dict(self.data["bom_lines"][0], line_id="L2", bom_id="B2", component_id="EDFA-20", component_revision="B"))
        r = self.run_data()
        self.assertTrue(any(x["rule_id"] == "S005" for x in r["structure_errors"]))
        self.assertEqual(r["summary"]["blocked_orders"], 1)

    def test_duplicate_position_and_uom_do_not_silently_pass(self):
        self.data["bom_lines"].append(dict(self.data["bom_lines"][0], line_id="L2", uom="M"))
        r = self.run_data()
        self.assertTrue({"S003", "S004"} <= {x["rule_id"] for x in r["structure_errors"]})
        self.assertEqual(r["summary"]["blocked_orders"], 1)

    def test_invalid_loss_rate_blocks_order(self):
        self.data["bom_lines"][0]["scrap_rate"] = 1
        r = self.run_data()
        self.assertEqual(r["summary"]["blocked_orders"], 1)
        self.assertEqual(r["supply_ledger"], [])

    def test_discrete_loss_rounds_up(self):
        self.data["bom_lines"][0]["scrap_rate"] = .1
        self.assertEqual(self.run_data()["net_shortages"][0]["gross_qty"], 12)

    def test_invalid_schema_and_duplicate_key_halt_all_planning(self):
        for mutation in ("string_qty", "duplicate", "nan", "null"):
            with self.subTest(mutation=mutation):
                data = copy.deepcopy(self.data)
                if mutation == "string_qty": data["inventory"][0]["quantity"] = "5"
                if mutation == "duplicate": data["materials"].append(data["materials"][0])
                if mutation == "nan": data["inventory"][0]["quantity"] = float("nan")
                if mutation == "null": data["inventory"] = None
                r = self.run_data(data)
                self.assertEqual(r["metadata"]["planning_status"], "INPUT_INVALID")
                self.assertEqual(r["mrp_details"], [])

    def test_missing_approval_is_created(self):
        self.add_po(status="PENDING_APPROVAL")
        row = self.run_data()["pending_approvals"][0]
        self.assertEqual(row["rule_id"], "A002")
        self.assertEqual(row["status"], "MISSING")

    def test_unknown_self_made_material_bom_blocks(self):
        self.data["materials"][1]["make_buy"] = "MAKE"
        r = self.run_data()
        self.assertEqual(r["summary"]["blocked_orders"], 1)
        self.assertTrue(any(x["rule_id"] == "S006" for x in r["structure_errors"]))

    def test_external_reservation_id_validation(self):
        self.data["allocations"] = [dict(allocation_id="A1", lot_id="LOT1", order_id="TYPO", quantity=1, status="ACTIVE")]
        r = self.run_data()
        self.assertTrue(any(x["rule_id"] == "S007" for x in r["structure_errors"]))
        self.assertEqual(r["net_shortages"][0]["shortage_qty"], 10)

    def test_repeat_runs_have_same_fingerprint_and_results(self):
        first, second = self.run_data(), self.run_data()
        self.assertEqual(first["metadata"]["input_sha256"], second["metadata"]["input_sha256"])
        first["metadata"].pop("generated_at")
        second["metadata"].pop("generated_at")
        self.assertEqual(first, second)


if __name__ == "__main__":
    unittest.main()
