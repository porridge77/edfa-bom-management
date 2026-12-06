# EDFA BOM 管理项目

一个可直接运行的中文 BOM 管理示例。以虚构企业「A-NET」生产 20dBm、23dBm EDFA 为背景，包含多层产品结构、物料主数据、库存与预留、采购在途、生产工单、审批台账和固定检查引擎。

项目路径：`D:\BOM_Management`。前端为 Vue + TypeScript + Tailwind CSS，后端保留 Python 3.10+ 标准库和原有规则引擎。业务输入为 UTF-8 JSON；网页只读展示输入，可重新检查并导出结果。

## 技术栈

| 层 | 技术 |
| --- | --- |
| 前端 | Vue 3.5、TypeScript 5.9（strict）、Vite 8.4 |
| 样式 | Tailwind CSS 4.3；源CSS仅导入库，不手写样式规则 |
| 图标 | Lucide开源图标（@lucide/vue） |
| 后端 | Python标准库HTTPServer、Decimal、JSON；原有规则和业务数据保留 |
| 离线报告 | Vite单文件构建 + 嵌入式JSON快照；无CDN运行依赖 |
| 测试 | Vitest、Vue Test Utils、Happy DOM；Python unittest |
| 工程 | pnpm锁文件、GitHub Actions持续集成 |

完整组件结构、版本及运行方式见 [技术栈说明](docs/技术栈说明.md)，第三方许可见 [第三方组件说明](docs/第三方组件说明.md)。

## 启动

运行环境：Python 3.10+、Node.js 22.12+（推荐24）、pnpm 11.25.0。首次克隆后双击 `build.bat`，或执行：

```powershell
cd D:\BOM_Management
pnpm --dir frontend install --frozen-lockfile
pnpm --dir frontend build
python main.py check
```

双击 `start.bat`，自动启动本地看板并打开浏览器；缺少前端构建产物时会先调用 `build.bat`。地址为 <http://127.0.0.1:8765>。关闭服务窗口或按 Ctrl+C 停止。前端构建完成后，普通运行和检查不再需要Node参与。

```powershell
cd D:\BOM_Management
python main.py serve
```

端口已占用时可运行 `python main.py serve --port 8766`。无需网页时双击 `check.bat`，或运行：

```powershell
python main.py check
```

`reports/dashboard.html` 是包含全部数据、样式和脚本的离线报告，双击即可查看，不需要启动服务。离线报告可以切页、筛选和导出，但不能重算。

开发前端时，先完成一次构建，在两个终端分别运行：

```powershell
# 终端1：Python后端
python main.py serve --no-browser

# 终端2：Vue开发服务器
pnpm --dir frontend dev
```

打开 <http://127.0.0.1:5173>，支持Vue热更新。`/api`和`/reports`代理到8765；开发后端端口如有变化，应同时修改`frontend/vite.config.ts`。生产运行仍用8765，不需要Vite服务。`pnpm --dir frontend preview`可在4173预览构建，也需要后端在8765运行。

## 本次模拟结果

固定快照日 **2026-12-06**，规则版本 **EDFA-1.0**。21 项物料、8 个 BOM 头、36 条 BOM 明细、4 张生产工单、21 个库存批次、5 条预留、8 条采购在途、4 条审批台账。

| 输出 | 记录数 | 代表案例 |
| --- | ---: | --- |
| 结构错误 | 5 | 循环、物料缺失、单耗/单位错误、重复位号、孤立BOM行 |
| 版本冲突 | 7 | 发布区间重叠、组件未准入、供应版本隔离、工单无唯一有效BOM |
| 净缺料 | 7 | 300mW泵浦4只、500mW泵浦18只等 |
| 待审批项 | 3 | 工程变更、物料准入、采购审批；1项逾期 |

2 张工单已计算、2 张受阻，结果为 **PARTIAL**。受阻工单 WO-003、WO-004 不消耗供应，也不计入已知缺料，不能用当前 7 条记录代表全厂全部缺口。异常是用于演示的刻意植入数据。

净缺料按「工单 + 物料 + 版本」汇总行数，不把不同物料、EA、M、G 的数量相加。

## 固定规则和净需求口径

`rules.json` 包含 15 条固定规则的编号、等级和说明；执行逻辑位于 `bom_manager/engine.py`，不支持通过配置关闭某条检查。规则类别为 S001–S007、V001–V004、N001–N002、A001–A002。规则目录说明见 [规则说明](docs/规则说明.md)。

1. 校验输入模式、主键、引用、单位、单耗、损耗及循环，再按工单指定版本和齐套日选择唯一的已发布有效 BOM。生效区间首尾均包含。
2. 工单按 `priority` 升序、`due_date` 升序、`order_id` 升序执行，数字越小越优先。即使高优先级工单交期较晚，也优先占用符合其需求日的供应。
3. 保护所有 ACTIVE 预留；EXT- 为外部工单。本工单先用自己的预留，再使用共享现货，再用需求日前的已确认采购余额。闲置预留不自动释放。
4. 从有效共享现货中为每个物料保护一次安全库存，不按工单重复扣除。安全库存不作为额外采购需求，也不以未来采购补库。
5. 排除质检、冻结、未来入库、未准入版本；排除未审批、取消、关闭及快照日前承诺但尚未收到的采购。晚于需求日到货不能抵扣当前工单。
6. 自制件先扣成品或半成品供应，再展开净投产量。子件需求 = 自制净额 × 单耗 ÷ (1 − 损耗率)。每条展开路径 EA 向上取整，M/G 向上保留6位。
7. 每笔库存和在途余额在整次运行中仅消耗一次，供应分配记录可追溯到批次、预留单或采购行。

独立核算案例：WO-001 的40台需求先扣3台成品，剩37台；光路组件再扣5套库存，需新制32套。300mW泵浦现存25只，减他单预留5只、安全库存2只，剩18只；按期采购12只已收2只，剩10只。所以缺料 `32 − 18 − 10 = 4只`。

## 输入维护和审批处理

修改 `data/*.json` 后，在看板点击「运行固定检查」，或运行 `python main.py check`。字段、枚举和关联关系见 [数据字典](docs/数据字典.md)。

`config.json` 的 `as_of_date` 是显式快照日，不跟随系统日期滚动。切换日期时应同时更新库存快照、采购到货状态和工单日期。工单需求日早于快照日时会被阻止，以免把当前库存当作历史库存。

审批页面是待办清单，不是真实审批工作流。责任人在实际业务中完成审批后，需同步台账状态及对应业务对象状态：物料的 `status` / `released_revisions`、BOM 的 `status` / 生效期、采购的 `status`。仅把审批台账标为 APPROVED，不会自动放行物料或采购。没有 PENDING 审批台账的草稿BOM、待准入物料或待审批采购会生成 A002 待补提项。

重置模拟数据（**会覆盖 data/ 中八张输入表**）：

```powershell
python main.py init-demo --force
python main.py check
```

未指定 `--force` 时，已有数据不会被重置。普通检查不修改原始输入。

## 输出与目录

```text
BOM_Management/
├── main.py                   命令行入口
├── build.bat                 安装锁定依赖、构建前端并生成报告
├── start.bat / check.bat      Windows启动和检查入口
├── config.json               固定快照和版本
├── rules.json                可审阅的固定规则目录
├── data/                     八张JSON输入表
├── bom_manager/              模拟数据、规则引擎、报告和本地服务
├── frontend/                 Vue + TypeScript前端源码与锁文件
│   ├── src/components/       表格、状态、BOM树等组件
│   ├── src/views/            总览视图
│   ├── src/composables/      API加载与离线状态
│   ├── src/lib/              API、表格列、BOM树和显示逻辑
│   └── tests/                前端组件与交互测试
├── web/                      构建生成的单文件页面及运行时许可
├── docs/                     数据字典和规则说明
├── tests/                    规则、净需求及报告测试
├── .github/workflows/ci.yml  自动验证工作流
└── reports/
    ├── dashboard.html        可离线交互的完整报告
    ├── summary.md            中文摘要和各类结果
    ├── report.json           全量结果、元数据和输入SHA-256
    ├── structure_errors.json 结构错误
    ├── version_conflicts.json版本冲突
    ├── net_shortages.json    已知净缺料
    ├── pending_approvals.json待审批项
    ├── supply_ledger.json    本次供应消耗明细
    └── mrp_details.json      多层展开及自制净额
```

`report.json` 另外包含 `order_status`、`supply_snapshot`（现存→预留→安全保护→共享现货）、`excluded_supply`。每次运行覆盖最近一版报告，不建立自动归档；需保留历史时请复制 reports/。结果带输入 SHA-256，输入和规则不变则指纹与业务结果不变。

`web/`、生成的`reports/`和`frontend/node_modules/`不提交到Git；从GitHub克隆后按启动步骤重建。离线报告同时内嵌运行时许可，另输出`reports/THIRD_PARTY_LICENSES.txt`。

## 验证与限制

```powershell
pnpm --dir frontend test
pnpm --dir frontend build
python -m unittest discover -s tests -v
python main.py check --fail-on-issues
```

已包含30项Python测试（原有28项业务测试及2项报告测试）与11项前端测试。覆盖手工核算、库存/在途不重复消耗、本单预留、安全库存、日期边界、版本阻塞，以及表格筛选、数值排序、分页、BOM循环显示、离线模式和API失败保留结果。GitHub Actions自动执行测试、类型检查、生产构建和模拟结果核对。

CLI的`--fail-on-issues`模式在四类结果有记录或工单受阻时返回2；一般检查正常生成报告返回0；读取/配置/运行失败返回1。样例故意含异常，CI模式返回2属于预期，GitHub Actions使用结果基准核对以区分演示异常和软件失败。

本项目是可运行的管理原型：不连接ERP，不含登录权限、在线编辑、多用户审批、产能排程、采购MOQ或替代料。需求日统一作为齐套日期，不倒推自制工序时间；采购建议按物料提前期给出。正式业务接入需明确库存快照和收货单的边界，确保采购已收部分已经进入库存，避免重复计算。
