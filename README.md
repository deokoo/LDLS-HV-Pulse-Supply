# LDLS 激光光源 · −20 kV 高压脉冲电源模块

> **⚠️ 安全警告**：20 kV 属于致命电压。本仓库是**原理设计 + 零基础知识库 + KiCad 图纸 + 可复现脚本**，
> **不是**可以直接投板、焊接、上电的样机图纸。任何实物实验必须先完成高压联锁、放电棒、
> 绝缘/爬电/局部放电评审和双人操作审批。详见 `LDLS高压脉冲电源知识库/08_测量调试与安全.md`。

LDLS（Laser-Driven Light Source）激光光源项目配套的高压脉冲电源模块。
本仓库把「为什么这么设计」和「怎么自己算出来」写全了，目标是让刚接手这个工作的人
不用翻聊天记录、不用猜指标，照着顺序读完就能上手。

---

## 0. 唯一有效的指标基线

**以本表为准。** 其他任何地方出现的旧数字都作废。

| 项目 | 有效值 | 说明 |
|---|---|---|
| 极性 / 峰值输出电压 | **负高压 −20 kV** | 不是正极性 |
| 负载 | **10 pF 电容** | 实际总电容需实测标定 |
| 上升沿 tr | **≤100 ns** | 10%→90% 或 0→峰值，见第 03 章定义 |
| 半高宽 FWHM | **3 µs ±5%**（2.85～3.15 µs） | 幅值一半处的全宽 |
| 重复频率 PRR | **100 Hz** | 设计选定值 |
| 负载电流峰值 | **约 1 A 量级** | 设计取 **2.0 A** 恒流充电前沿 |
| 单脉冲储能 | 2.0 mJ | ½CV² |
| 单脉冲电荷 | 200 nC | Q = CV |

**两处必须记住的更正：**

1. **「10 A」是笔误**，已从全部有效设计中删除。
2. **原 10 级 Marx 方案整体作废**：输出为正极性、每级 2.2 kV 超出 1700 V 器件耐压、
   UF1007（1 kV）扛不住反压、储能电容串联后仅 100 pF 与 10 pF 负载严重失配、
   且无法形成 3 µs 半高宽。相关文件仅作历史存档。

**一个不能回避的物理约束：**

```
I = C · ΔV / Δt = 10 pF × 20 kV / 100 ns = 2.0 A
```

所以「1 A 量级」与 2 A 设计值同数量级。若要求峰值**严格不超过 1 A**，
则 −20 kV、10 pF、100 ns 三个条件无法同时成立，必须放宽其中一项。

---

## 1. 三十秒导航：我该先看哪个文件

| 你的角色 / 目的 | 直接打开 |
|---|---|
| **零基础，从原理开始学**（推荐起点） | `LDLS高压脉冲电源知识库/00_INDEX.md` → 按 01→10 顺序读 |
| 想要一个能双击离线看的网页 | `LDLS高压脉冲电源零基础入门.html`（暗色科技风单页，左侧 104 项目录 + 搜索） |
| 只看正式设计结论与 BOM | `LDLS_Neg20kV_设计说明.html` |
| 看电路图（不想开 KiCad） | `LDLS_Neg20kV_Design.pdf`，或 `LDLS_Neg20kV_Main_preview.png` / `LDLS_Neg20kV_StackDetail_preview.png` |
| 看 PCB 布局 / EQ-99 参考 | `LDLS_Neg20kV_Main_pcb_preview.png`、`LDLS_Neg20kV_Stage_pcb_preview.png`，或知识库 `11_PCB布局与EQ-99参考.md` |
| 用 KiCad 打开工程 | `LDLS_Neg20kV.kicad_pro`（KiCad 10），层次化根图 `LDLS_Neg20kV.kicad_sch`；PCB 直接打开两块 `.kicad_pcb` |
| 验证波形 / 自己改参数 | `gen_waveform.py`，改 `C` 后运行看 FWHM 变化 |
| 复现全部图纸 | `gen_neg20kv.py`（依赖 `sch_common.py`） |
| 查公式、单位、术语、避坑 | `LDLS高压脉冲电源知识库/10_速查与FAQ.md` |

**学习路线（别跳章）**：01–03 建立直觉 → **04 手推全部数字（核心）** → 05–07 看懂电路 → 08–10 上手干活。

---

## 2. 目录说明

目录结构**保持原样**，因为生成脚本和 KiCad 工程都依赖相对路径；重组会让它们跑不起来。

### 2.1 当前有效成果

| 路径 | 内容 |
|---|---|
| `LDLS高压脉冲电源知识库/` | **11 篇零基础 Markdown**（`00_INDEX` + `01`～`10`）+ `build_kb.py` |
| `LDLS高压脉冲电源零基础入门.html` | 由上述 Markdown 自动汇总的单页阅读版；改完 md 跑 `build_kb.py` 即同步 |
| `LDLS_Neg20kV.kicad_pro` / `.kicad_sch` | KiCad 10 层次化工程（根图） |
| `LDLS_Neg20kV_Main.kicad_sch` | 主功率回路（子图 `Main Power`，含 `[F]` 灯头接口与点火确认区块 R_TIA / PD1 / J1 / IGN_PD） |
| `LDLS_Neg20kV_StackDetail.kicad_sch` | 单级 SiC 串联开关 + 浮置栅极驱动（子图 `Stack Detail`） |
| `LDLS_Neg20kV_Main.kicad_pcb` | **Rev C 主回路高压板**（200×100 mm：−23 kV 高压岛 / VOUT 脉冲岛 / GND 铺铜 / 控制岛，1 mm 爬电铣槽） |
| `LDLS_Neg20kV_Stage.kicad_pcb` | **Rev C 单级堆栈模块板**（70×50 mm，×16 串联，含逻辑/隔离铣槽） |
| `LDLS_Neg20kV_*_pcb.svg` / `*_pcb_preview.png` | 两块 PCB 的矢量图与位图预览 |
| `LDLS_Neg20kV_*_drc.rpt` | 两块 PCB 的 DRC 报告（均为 0 违规 / 0 未连接） |
| `gen_pcb_v2.py` | 用 KiCad 自带 `pcbnew` 生成上述两块 PCB 的脚本 |
| `LDLS_Neg20kV_Design.pdf` / `.net` | 图纸 PDF 与网表 |
| `LDLS_Neg20kV_设计说明.html` | 正式技术说明、计算、BOM、ERC 结果、未完成事项 |
| `LDLS_Neg20kV_waveform.csv/.svg/.png` | 理想波形的数值验证、矢量图、位图 |
| `LDLS_Neg20kV_*_preview.png` | 两张原理图渲染预览 |
| `LDLS_Neg20kV_*_erc.rpt` | ERC 检查报告 |
| `LDLS_Neg20kV_svg/` | KiCad 导出的矢量图纸 |
| `gen_neg20kv.py` / `sch_common.py` / `gen_waveform.py` | 可复现生成脚本 |
| `LDLS_Neg20kV_seed.kicad_sch` | 生成脚本使用的符号库种子 |
| `README.md` / `.gitignore` | 本文件与忽略规则 |

### 2.2 历史存档（**已作废，勿作为设计依据**）

| 路径 | 说明 |
|---|---|
| `LDLS_Marx*` / `gen_marx.py` | 原 10 级 Marx 方案，极性/耐压/储能均不合格 |
| `LDLS_GateDriver*` / `gen_driver.py` | 配套的单级栅极驱动板草图 |
| `LDLS高压脉冲电源知识库.html` | **旧版**知识库，基于作废指标（10 A / 正 Marx） |
| `legacy_pcb_v0/` | 旧版单板 PCB 草稿（13 个元件挤在 125 mm 内、无高压隔离带），已被 Rev C 两块板取代 |
| 各类 `*_zoom*.png` / `kicad_*_screen.png` | 过程截图，部分未上传 |

### 2.3 未上传的内容

`.workbuddy/`、`.history/`、`*.lck`、`*.bak`、`*.kicad_prl`、`__pycache__/`
以及临时验证截图，均由 `.gitignore` 排除。

---

## 3. 核心物理量（可直接抄进计算书）

| 量 | 公式 | 结果 |
|---|---|---|
| 单脉冲能量 | `E = ½ C V²` | 2.0 mJ |
| 单脉冲电荷 | `Q = C V` | 200 nC |
| 前沿恒流 | `I = C V / tr` | 2.0 A |
| 放电电阻 | `RD = (FWHM − tr/2) / (C · ln2)` | **425.6 kΩ**（工程取 425 kΩ/1%，30 kV） |
| RC 时间常数 | `τ = RD · C` | 4.256 µs |
| 理想半高宽 | `FWHM = τ·ln2 + tr/2` | **3.00 µs**，满足 ±5% |
| 100 Hz 负载平均功率 | `P = E · PRR` | 0.2 W |

**最容易失守的不是电阻精度，而是 C_total 是否真为 10 pF。**
高压探头、同轴电缆、MOSFET 输出电容 Coss、均压电容链都会并进来，
必须实测总电容后反标 RD。详见第 04 章的误差预算与错法对照表。

另一个原理阶段容易忽略的坑：均压电阻 `1 MΩ × 16` 跨 23 kV，
每只约 **2.07 W**、整串约 **33 W** 持续损耗，普通 1206 贴片会发烫，
需选 ≥3 W / 2 kV 高压电阻或改有源均压。已列为待决策点。

---

## 4. 当前方案一句话

**16 只 ROHM SCT2750NYTB（1700 V / 14 A pulse）串联作高压开关**，
0～100 ns 以约 2.0 A 恒流把 10 pF 负载线性充到 −20 kV，
关断后由 425.6 kΩ 高压电阻指数放电形成 3 µs 半高宽。
−23 kV 母线、串联总耐压 27.2 kV、单级稳态约 1.44 kV。

要点：

- 每级静态均压 1 MΩ/2 kV、动态均压 100 pF/2 kV；
- `STGAP2SCM` 4 A 隔离栅极驱动（**约 1700 V 隔离**，带米勒钳位）；
- **STGAP2SCM 没有 DESAT 引脚**，过流保护必须由母线 shunt + 隔离放大器 + 外部比较器实现；
- 该隔离额定值**不能**作为控制侧与 20 kV 危险电压之间的安全隔离屏障，
  相邻级间约 1.44 kV 仍需按器件资料核对工作/瞬态绝缘配合。

---

## 4.1 PCB（Rev C · 参考 EQ-99 分体式架构）

参考 Energetiq EQ-99（LDLS）的公开架构——**灯头与控制器分体、高压只在点火瞬间施加、光探测器确认等离子体建立后立即撤高压**——
把原理图补上 `[F] LDLS 灯头接口与点火确认` 区块，并把 PCB 拆成两块可复现的板：

| 板 | 尺寸 | 要点 |
|---|---|---|
| `LDLS_Neg20kV_Stage.kicad_pcb`（×16 串联） | 70×50 mm | 单级 1.44 kV；`U1` 下方 1.4×22 mm 铣槽隔离逻辑域（+3V3/PWM/GND_LOGIC）与浮置域（+15V/GNDISO/栅极）；`GNDISO` 经 1 个过孔换 B.Cu；栅极环路最短；`P1/P2` 1.5 mm² 焊线盘 |
| `LDLS_Neg20kV_Main.kicad_pcb`（×1） | 200×100 mm | −23 kV 高压岛（P_HV→R1→D1→C1→P_STK）、−20 kV VOUT 母线（D2/J1/CL/RD）、下部 GND 铺铜（R2 采样入地）、右下 3.3 V 控制岛（J3/PD1/R_TIA + GND_LOGIC 铺铜）；y=64~65 mm 处 1 mm 铣槽横贯 8~156 mm，正好穿过 C1/D2/J1/CL/RD 的上下焊盘之间 |

- `[F]` 区块新增元件：`J1`（LDLS_LAMP，VOUT↔LAMP_RTN）、`PD1`（光检测，阴极 +3V3）、`R_TIA` 10 kΩ、`IGN_PD` 信号到 FPGA（经比较器）；
- 主回路板丝印 NOTES 1~5 写明：RD 需 6 只高压电阻串联油浸/硅胶、J1 用 20 kV 硅胶线、GND_LOGIC 与 GND 只在电源入口单点相连、
  开槽只增加爬电、20 kV 仍需灌封/空气距离评审；
- **DRC：两块板均为 0 违规 / 0 未连接**（`LDLS_Neg20kV_Main_drc.rpt`、`LDLS_Neg20kV_Stage_drc.rpt`）；
- 这两块板是**工程参考布局**（连接正确、可复现、DRC 干净），不是已通过 20 kV 绝缘评审的量产图。详见知识库第 11 章。

---

## 5. 如何复现

环境：Windows + **KiCad 10**（`kicad-cli.exe`）、**Python 3.13**、可选 Chrome（渲染 SVG→PNG）。

```bash
# 1) 重新生成层次原理图（会覆盖 Main / StackDetail 两张子图）
python gen_neg20kv.py

# 2) ERC 检查
kicad-cli sch erc --exit-code-violations -o LDLS_Neg20kV_Root_erc.rpt LDLS_Neg20kV.kicad_sch

# 3) 导出 PDF 与网表
kicad-cli sch export pdf   --output LDLS_Neg20kV_Design.pdf LDLS_Neg20kV.kicad_sch
kicad-cli sch export netlist --output LDLS_Neg20kV_Design.net LDLS_Neg20kV.kicad_sch

# 4) 波形数值验证（输出 csv / svg / png）
python gen_waveform.py

# 5) 重新生成单页 HTML 知识库（改完任意 md 后跑）
cd LDLS高压脉冲电源知识库 && python build_kb.py

# 6) 重新生成两块 PCB（必须用 KiCad 自带 python，里面才有 pcbnew 模块）
"D:/Program Files/KiCad/10.0/bin/python.exe" gen_pcb_v2.py

# 7) PCB DRC 与 SVG 预览
kicad-cli pcb drc --format report --severity-all -o LDLS_Neg20kV_Main_drc.rpt  LDLS_Neg20kV_Main.kicad_pcb
kicad-cli pcb drc --format report --severity-all -o LDLS_Neg20kV_Stage_drc.rpt LDLS_Neg20kV_Stage.kicad_pcb
kicad-cli pcb export svg --mode-single --fit-page-to-board --exclude-drawing-sheet ^
  -l "F.Cu,F.Silkscreen,Edge.Cuts" -o LDLS_Neg20kV_Main_pcb.svg LDLS_Neg20kV_Main.kicad_pcb
kicad-cli pcb export svg --mode-single --fit-page-to-board --exclude-drawing-sheet ^
  -l "F.Cu,F.Silkscreen,Edge.Cuts" -o LDLS_Neg20kV_Stage_pcb.svg LDLS_Neg20kV_Stage.kicad_pcb
```

当前检查结果：层次工程 ERC **0 error / 1 warning**
（唯一警告为 `lib_symbol_mismatch`，来自脚本内嵌 STGAP2SCM 符号与官方库显示定义差异，
不影响电气连接）；网表 13 个实际元件、15 个网络（含 `[F]` 区块的 `IGN_PD`、`LAMP_RTN`）。
网表导出时的「批注错误」提示源于脚本生成文件缺少完整 annotation 标记，网表内容正常。
两块 PCB 的 DRC 均为 **0 违规 / 0 未连接**。

---

## 6. 尚未完成的工程验证（别跳过）

- [ ] 16 级有源均压、同步驱动与光纤分配
- [ ] 恒流环稳定性、100 ns 关断速度、SPICE / PCB 寄生仿真
- [ ] 关断尖峰与 RCD 参数实测
- [ ] 20 kV 爬电距离、绝缘、局部放电、PCB 分区评审（Rev C 两块板已给出分区/开槽草案，见 4.1 节与知识库第 11 章；仍需按 20 kV 标准逐项评审）
- [ ] 电缆寄生电容对 FWHM 的标定（目标总负载电容约 8～12 pF）
- [ ] 均压电阻功耗/温升与有源均压方案定案

**强烈推荐的低风险验证法（第 09 章）**：等比缩比 `V÷100、C×100、R÷100` 后，
Q、I、tr、τ、FWHM **全部不变**，能量降到 1/100 —— 可在 **200 V** 下把
100 ns 前沿、3 µs 脉宽、恒流环、16 路同步全部验证完，不必先碰 20 kV。

---

## 7. 安全底线（摘要）

20 kV 为致命电压，样机必须：

- 高压联锁（门禁/急停/断电自动放电）、放电棒、双人操作、无关人员清场；
- 上电前用放电棒确认母线储能电容（1 nF / 25 kV，约 265 mJ）已泄放；
- 输出测量用 1000:1 补偿分压器或 20 kV 高压探头，普通示波器探头严禁直接接入；
- 绝缘、爬电、局部放电按 20 kV 等级评审，不以本仓库图纸代替安全评审。

完整 SOP、检查清单与带宽计算见 `LDLS高压脉冲电源知识库/08_测量调试与安全.md`。

---

## 8. 维护说明

- 知识库内容以 `LDLS高压脉冲电源知识库/*.md` 为唯一源，
  `LDLS高压脉冲电源零基础入门.html` 由 `build_kb.py` 生成，**不要直接改 HTML**。
- 指标基线只认本 README 第 0 节与 `00_INDEX.md` 的 0.1 节，两处保持一致。
- 新增图纸或脚本后，同步更新本 README 第 2 节目录表。

仓库：<https://github.com/deokoo/LDLS-HV-Pulse-Supply>
