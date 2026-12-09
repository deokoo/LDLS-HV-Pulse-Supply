# -*- coding: utf-8 -*-
"""
LDLS 20kV 固态 Marx 发生器 —— 完整 10 级原理图 (实线版)
布局原则:
  · 顶部充电母线 VCH (水平实线), 10 条竖直充电支路成梳状
  · 每级 R -> D -> C -> Q 竖直串联, Rp 并联在 Q 漏源, 全部实线
  · 底部触发母线 TRIG_MARX (水平实线), 10 条栅极引线
  · 级间串联链走规则的阶梯折线 (x+18 上浮 -> x+24 接下级电容上端)
  · 功能分区虚线框 + 图例, 文字显式定位避免重叠
"""
import os
import sch_common as S

BASE = os.path.dirname(os.path.abspath(__file__))
SEED = os.path.join(BASE, "LDLS_Marx_work.kicad_sch")
OUT = os.path.join(BASE, "LDLS_Marx.kicad_sch")
S.ROOT_UUID = "3e09297f-e60e-40ec-a711-8931b718ecdd"

FP = {
    "R": "Resistor_SMD:R_1206_3216Metric",
    "D": "Diode_SMD:D_SOD-123",
    "C": "Capacitor_SMD:C_1206_3216Metric",
    "Q": "Package_TO_SOT_SMD:TO-263-2",
    "CL": "Capacitor_SMD:C_0603_1608Metric",
}

symbols, wires, labels, texts, shapes = [], [], [], [], []
W = wires.extend
L = labels.append
T = texts.append

# ---------- 分区框 ----------
shapes.append(S.rect(14, 26, 316, 112))
shapes.append(S.rect(14, 116, 190, 168))
shapes.append(S.rect(196, 116, 300, 168))
T = texts.append
texts.append(S.text("[1] MARX 功率级  x10   (2.2kV/级 串联叠加 -> 20kV)", 16, 22, 1.4))
texts.append(S.text("[2] 输出 / 尾切 / 负载", 198, 112, 1.4))
texts.append(S.text("[3] 网络定义与工作原理", 16, 112, 1.4))

# ---------- 充电母线 ----------
symbols.append(S.sym("power:VCC", "#PWR01", "VCH", 16, 32,
                     hide_text=True, project="LDLS_Marx"))
W(S.path((16, 32), (20, 32)))
W(S.path((20, 32), (294, 32)))          # 充电母线贯穿 10 级
texts.append(S.text("VCH 2.2kV DC (外购高压充电电源)", 20, 28, 1.1))

# ---------- 触发母线 ----------
W(S.path((16, 105), (294, 105)))
L(S.label("TRIG_MARX", 16, 105, 1.1, "left top"))

N = 10
DX = 30
X0 = 24

for i in range(1, N + 1):
    x = X0 + (i - 1) * DX
    nx = x + DX                          # 下一级列中心

    # --- 元件 ---
    symbols.append(S.sym("Device:R", "R%d" % i, "1M", x, 44, FP["R"],
                         ref_at=(x + 4, 40), val_at=(x + 4, 44), size=0.9,
                         project="LDLS_Marx"))
    symbols.append(S.sym("Device:D", "D%d" % i, "UF1007", x, 55, FP["D"],
                         ref_at=(x - 1, 59), val_at=(x - 1, 62), size=0.9,
                         project="LDLS_Marx"))
    symbols.append(S.sym("Device:C", "C%d" % i, "1nF/2.2kV", x, 71, FP["C"],
                         ref_at=(x + 5, 68), val_at=(x + 5, 73), size=0.9,
                         project="LDLS_Marx"))
    symbols.append(S.sym("Transistor_FET:Q_NMOS_DGS", "Q%d" % i, "SiC 1700V",
                         x - 2, 88, FP["Q"],
                         ref_at=(x - 13, 81), val_at=(x - 13, 85), size=0.9,
                         project="LDLS_Marx"))
    symbols.append(S.sym("Device:R", "Rp%d" % i, "660k", x + 10, 88, FP["R"],
                         ref_at=(x + 11, 86), val_at=(x + 11, 91), size=0.9,
                         project="LDLS_Marx"))

    # --- 充电支路: 母线 -> R -> D(A->K) -> C 上端 ---
    W(S.path((x, 32), (x, 41)))                                   # 母线到 R.pin1
    wires.append(S.junction(x, 32))                                # 母线 T 接点
    W(S.path((x, 47), (x + 6, 47), (x + 6, 55), (x + 3, 55)))    # R.pin2 -> D 阳极
    W(S.path((x - 3, 55), (x - 6, 55), (x - 6, 68), (x, 68)))    # D 阴极 -> C.pin1

    # --- 电容下端 -> Q 漏极 ---
    W(S.path((x, 74), (x, 84)))

    # --- 均压电阻 Rp 并联在 Q 的 D / S ---
    W(S.path((x, 84), (x + 10, 84), (x + 10, 85)))
    W(S.path((x, 92), (x + 10, 92), (x + 10, 91)))
    wires.append(S.junction(x, 84))
    wires.append(S.junction(x, 92))

    # --- 栅极 -> 触发母线 ---
    W(S.path((x - 6, 88), (x - 8, 88), (x - 8, 105)))
    wires.append(S.junction(x - 8, 105))

    # --- 级间串联阶梯: Q_i 源极 -> C_{i+1} 上端 (T_{i+1}) ---
    if i < N:
        W(S.path((x + 10, 92), (x + 18, 92), (x + 18, 78),
                 (nx - 6, 78), (nx - 6, 68)))
        wires.append(S.junction(nx - 6, 68))
    else:
        # 第 10 级: 串联链终点即输出 VOUT
        W(S.path((x + 10, 92), (x + 16, 92), (x + 16, 78), (x + 22, 78)))
        L(S.label("VOUT", x + 22, 78, 1.2))

# ---------- 输出 / 尾切 / 负载 ----------
# Q11 尾切开关
symbols.append(S.sym("Transistor_FET:Q_NMOS_DGS", "Q11", "SiC 1700V 尾切",
                     230, 145, FP["Q"], ref_at=(216, 134), val_at=(216, 138),
                     size=1.0, project="LDLS_Marx"))
# C_L 负载电容
symbols.append(S.sym("Device:C", "CL", "10pF", 260, 144, FP["CL"],
                     ref_at=(264, 138), val_at=(264, 142), size=1.0,
                     project="LDLS_Marx"))

# VOUT 水平线: Q11 漏极 (232,141) -> CL.pin1 (260,141)
W(S.path((226, 141), (232, 141)))
W(S.path((232, 141), (260, 141)))
L(S.label("VOUT", 226, 141, 1.1, "left top"))
# TRIG_CUT
W(S.path((226, 145), (218, 145)))
L(S.label("TRIG_CUT", 218, 145, 1.0, "right bottom"))
# GND 回路
W(S.path((232, 149), (232, 158), (260, 158)))
W(S.path((260, 147), (260, 158)))
wires.append(S.junction(260, 158))
L(S.label("GND", 246, 158, 1.1, "left top"))

texts.append(S.text("Q11 尾切: 主触发后 +3us 导通, 把负载电容放电形成 3us 脉宽", 200, 158, 1.1))
texts.append(S.text("CL = 10pF (Pockels cell 等效负载)   VOUT = 10 x 2.2kV = 20kV", 200, 163, 1.1))

# ---------- 标题与图例 ----------
texts.append(S.text("LDLS 高压脉冲电源 · 固态 Marx 发生器 (完整 10 级) · 20kV / 3us / 前沿 100ns", 14, 8, 2.0))
texts.append(S.text("负载 10pF · 单脉冲 2mJ · 充电 2.2kV DC(外购) · 每级 1M + UF1007 + 1nF/2.2kV + SiC 1700V + 660k", 14, 13, 1.2))

texts.append(S.text("网络: VCH 2.2kV 充电母线(顶部) | TRIG_MARX 光纤同步触发(底部) | VOUT 20kV 输出 | GND 参考地", 18, 122, 1.15))
texts.append(S.text("充电: Q1~Q10 全关断, VCH 经各级 R+D 把 C1~C10 并联充至 2.2kV, 二极管正向导通。", 18, 129, 1.15))
texts.append(S.text("放电: Q1~Q10 同步导通, 二极管反偏隔离, 10 个电容串联叠加, VOUT 得约 20kV。", 18, 136, 1.15))
texts.append(S.text("脉宽: 3us 后 Q11 尾切导通, 对 CL 放电形成 3us 半高宽; 100ns 前沿由开关/栅极驱动决定。", 18, 143, 1.15))
texts.append(S.text("平顶: dv/dt 约 0, 10pF 自保压, 允许输出阻抗达 2.85MΩ, 故无需 PFN 平顶网络。", 18, 150, 1.15))
texts.append(S.text("安全: 20kV 致命电压, 爬电距离 >=20mm, 须高压实验室/联锁/放电棒/双人操作与安全评审。", 18, 157, 1.15))
texts.append(S.text("配套: LDLS_GateDriver.kicad_sch 单级栅极驱动板 (10 级复用)", 18, 164, 1.15))

S.build(OUT, "LDLS_Marx_10Stage", SEED, "LDLS_Marx",
        symbols, wires, labels, texts, shapes, paper="A3", root_uuid=S.ROOT_UUID)
print("Generated:", OUT)
print("  symbols=%d wires/junc=%d labels=%d texts=%d shapes=%d" %
      (len(symbols), len(wires), len(labels), len(texts), len(shapes)))
