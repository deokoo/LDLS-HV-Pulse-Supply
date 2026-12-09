# -*- coding: utf-8 -*-
"""
LDLS Marx 单级栅极驱动板 (10 级复用) —— 实线分区版
六个功能分区用虚线框隔开, 区内信号用实线连接, 跨区/电源用网络标签。
隔离屏障用竖直虚线标出 (左=逻辑侧 GND, 右=浮置侧 VEE_5V)。
"""
import os
import sch_common as S

BASE = os.path.dirname(os.path.abspath(__file__))
SEED = os.path.join(BASE, "LDLS_GateDriver_seed.kicad_sch")
OUT = os.path.join(BASE, "LDLS_GateDriver.kicad_sch")
S.ROOT_UUID = "7c1a4e52-9b83-4d16-a0f5-2e6b8c4d91aa"

FP = {
    "R": "Resistor_SMD:R_1206_3216Metric",
    "C": "Capacitor_SMD:C_1206_3216Metric",
    "D": "Diode_SMD:D_SOD-123",
    "DZ": "Diode_SMD:D_SMB",
    "IC8": "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm",
    "IC3": "Package_TO_SOT_SMD:SOT-223-3_TabPin2",
    "TX": "Transformer_THT:Transformer_CHK_EI30-2VA_2xSec",
    "Q": "Package_TO_SOT_SMD:TO-263-2",
}

symbols, wires, labels, texts, shapes = [], [], [], [], []
W, L = wires.extend, labels.append
P = "LDLS_GateDriver"

def add(lib, ref, val, x, y, fp, ra, va, size=1.0):
    symbols.append(S.sym(lib, ref, val, x, y, fp, ref_at=ra, val_at=va,
                         size=size, project=P))

def lab(t, x, y, just="left bottom", size=1.0):
    L(S.label(t, x, y, size, just))

def junc(x, y):
    wires.append(S.junction(x, y))

# ================= 分区框 & 隔离屏障 =================
ZONES = [
    (16, 26, 96, 92), (104, 26, 186, 92), (104, 100, 186, 170),
    (194, 26, 262, 92), (194, 100, 262, 170), (270, 26, 320, 170),
]
for z in ZONES:
    shapes.append(S.rect(*z))
# 隔离屏障: 穿过驱动芯片与变压器 (逻辑侧 | 浮置侧)
shapes.append(S.line((144, 30), (144, 88)))
shapes.append(S.line((144, 104), (144, 166)))

texts.append(S.text("[1] 光纤输入 / 隔离整形 / 3V3 LDO", 18, 22, 1.3))
texts.append(S.text("[2] 隔离栅极驱动 STGAP2SCM (4A / 5kV)", 106, 22, 1.3))
texts.append(S.text("[3] 5kV 隔离电源 +15V / -5V", 106, 96, 1.3))
texts.append(S.text("[4] 栅极电阻 / 米勒钳位 / Vgs 限幅", 196, 22, 1.3))
texts.append(S.text("[5] 退饱和 (DESAT) 保护", 196, 96, 1.3))
texts.append(S.text("[6] RCD 缓冲 + 功率级接口", 272, 22, 1.3))
texts.append(S.text("ISO 5kV  左:逻辑地 GND   右:浮置地 VEE_5V", 106, 176, 1.1))

# ================= [1] 光纤输入区 =================
# 6N135 高速光耦: 1/4=NC, 2=LED_A, 3=LED_K, 5=GND, 6=VO, 7=VB, 8=VCC
add("Isolator:6N135", "U2", "6N135", 56, 58, FP["IC8"],
    (48, 48), (48, 68), 1.0)
W(S.path((42, 56), (50, 56)))                     # LED 阳极
lab("FIBER_IN_A", 42, 56, "right top")
W(S.path((42, 60), (50, 60)))                     # LED 阴极
lab("FIBER_IN_K", 42, 60, "right bottom")
W(S.path((62, 54), (72, 54), (72, 46)))           # VCC -> +3V3
lab("+3V3", 72, 46, "left top")
W(S.path((62, 62), (72, 62), (72, 70)))           # GND
lab("GND", 72, 70, "left top")
W(S.path((62, 56), (68, 56), (68, 62)))           # 基极 -> GND
junc(68, 62)
W(S.path((62, 60), (88, 60)))                     # 输出 -> 逻辑触发
lab("TRIG_LOGIC", 88, 60)

# AMS1117-3.3 LDO
add("Regulator_Linear:AMS1117-3.3", "U3", "AMS1117-3.3", 32, 78, FP["IC3"],
    (22, 72), (22, 86), 1.0)
W(S.path((20, 78), (26, 78)))                     # +5V 输入
lab("+5V", 20, 78, "left bottom")
W(S.path((38, 78), (36, 78), (36, 46), (72, 46)))  # VO -> +3V3 网络
junc(72, 46)
W(S.path((32, 84), (32, 88)))
lab("GND", 32, 88, "left top")

# ================= [2] 隔离栅极驱动 =================
add("Driver_FET:STGAP2SCM", "U1", "STGAP2SCM", 144, 58, FP["IC8"],
    (128, 34), (128, 80), 1.0)
# 输入侧 (逻辑)
W(S.path((134, 56), (112, 56)))
lab("TRIG_LOGIC", 112, 56)
W(S.path((134, 60), (112, 60)))
lab("GND", 112, 60)
W(S.path((142, 50), (142, 42)))
lab("+3V3", 142, 42, "left top")
W(S.path((142, 66), (142, 74)))
lab("GND", 142, 74, "left top")
# 输出侧 (浮置)
W(S.path((146, 50), (146, 42)))
lab("+15V", 146, 42, "left top")
W(S.path((146, 66), (146, 74)))
lab("VEE_5V", 146, 74, "left top")
W(S.path((154, 56), (176, 56)))
lab("GATE_DRV", 176, 56)
W(S.path((154, 60), (176, 60)))
lab("CLAMP", 176, 60)

# ================= [3] 隔离电源变压器 =================
add("Device:Transformer_1P_2S", "T1", "EI30 5kV", 144, 132, FP["TX"],
    (128, 108), (128, 158), 1.0)
W(S.path((136, 128), (116, 128)))
lab("VCC_ISO_IN", 116, 128)
W(S.path((136, 136), (116, 136)))
lab("GND", 116, 136)
W(S.path((152, 124), (172, 124)))
lab("+15V", 172, 124)
W(S.path((152, 130), (172, 130)))
lab("VEE_5V", 172, 130)
W(S.path((152, 134), (172, 134)))
lab("VEE_5V", 172, 134)
W(S.path((152, 140), (172, 140)))
lab("-5V", 172, 140)

# ================= [4] 栅极网络 =================
# 开通电阻 Rg1
add("Device:R", "Rg1", "10R", 208, 52, FP["R"], (210, 45), (210, 58), 1.0)
W(S.path((196, 49), (208, 49)))
lab("GATE_DRV", 196, 49)
W(S.path((208, 55), (208, 64), (250, 64)))        # GATE_OUT 主线
junc(216, 64)
junc(224, 64)
lab("GATE_OUT", 250, 64)
# 关断电阻 Rg2
add("Device:R", "Rg2", "2R2", 224, 52, FP["R"], (226, 45), (226, 58), 1.0)
W(S.path((196, 43), (224, 43), (224, 49)))
lab("CLAMP", 196, 43)
W(S.path((224, 55), (224, 64)))
# Vgs 限幅稳压管
add("Device:D_Zener", "DZ1", "18V 双向", 216, 78, FP["DZ"],
    (204, 72), (204, 84), 1.0)
W(S.path((216, 64), (216, 78), (219, 78)))        # A 接 GATE_OUT
W(S.path((213, 78), (200, 78)))                   # K 接 VEE_5V
lab("VEE_5V", 200, 78)

# ================= [5] 退饱和保护 =================
add("Device:D", "D1", "ES1J 600V", 216, 112, FP["D"],
    (204, 106), (204, 118), 1.0)
W(S.path((196, 112), (213, 112)))                 # 阴极 <- 漏极
lab("DRAIN_SENSE", 196, 112)
W(S.path((219, 112), (219, 124)))                 # 阳极 -> DESAT 节点
W(S.path((210, 124), (240, 124)))
junc(219, 124)
junc(210, 124)
junc(240, 124)
lab("DESAT", 226, 124)

add("Device:R", "R1", "1k", 210, 134, FP["R"], (200, 128), (200, 140), 1.0)
W(S.path((210, 124), (210, 131)))
W(S.path((210, 137), (210, 146)))
lab("+15V", 210, 146, "left top")
add("Device:C", "C1", "100pF", 240, 134, FP["C"], (244, 128), (244, 140), 1.0)
W(S.path((240, 124), (240, 131)))
W(S.path((240, 137), (240, 146)))
lab("VEE_5V", 240, 146, "left top")

# ================= [6] RCD 缓冲 + 功率接口 =================
# A 线 (DRAIN_SENSE) y=44
W(S.path((274, 44), (310, 44)))
lab("DRAIN_SENSE", 274, 44, "left top")
# R2 与 D2 并联于 A-B
add("Device:R", "R2", "10k/3W", 280, 56, FP["R"], (284, 50), (284, 62), 1.0)
W(S.path((280, 44), (280, 53)))
junc(280, 44)
W(S.path((280, 59), (280, 66)))
add("Device:D", "D2", "UF1007", 304, 55, FP["D"], (298, 49), (298, 62), 1.0)
W(S.path((301, 55), (301, 44)))
junc(301, 44)
W(S.path((307, 55), (307, 66)))
junc(307, 66)
# B 线 y=66
W(S.path((280, 66), (310, 66)))
junc(280, 66)
junc(292, 66)
# C2 接 B-C
add("Device:C", "C2", "1nF/2kV", 292, 78, FP["C"], (296, 72), (296, 84), 1.0)
W(S.path((292, 66), (292, 75)))
W(S.path((292, 81), (292, 90)))
# C 线 (VEE_5V) y=90
W(S.path((274, 90), (292, 90)))
lab("VEE_5V", 274, 90, "left top")

# 功率 MOSFET 接口
add("Transistor_FET:Q_NMOS_DGS", "Q1", "SiC 1700V", 296, 124, FP["Q"],
    (272, 112), (272, 132), 1.0)
W(S.path((298, 120), (298, 100), (274, 100)))     # 漏极
lab("DRAIN_SENSE", 274, 100, "left top")
W(S.path((292, 124), (274, 124)))                 # 栅极
lab("GATE_OUT", 274, 124)
W(S.path((298, 128), (298, 140), (274, 140)))     # 源极
lab("VEE_5V", 274, 140, "left top")

# ================= 标题与图例 =================
texts.append(S.text("LDLS Marx 单级栅极驱动板 (10 级复用)  ·  实线信号流 / 虚线框分区 / 5kV 隔离屏障", 14, 8, 1.9))
texts.append(S.text("栅极电源 +15V / -5V 浮置 · 驱动峰值 4A · 接口 GATE_OUT / DRAIN_SENSE / VEE_5V", 14, 13, 1.2))

texts.append(S.text("[1] FIBER_IN_A/K -> 6N135 光纤隔离整形 -> TRIG_LOGIC; AMS1117 由 +5V 产生逻辑侧 +3V3", 14, 182, 1.15))
texts.append(S.text("[2] STGAP2SCM: IN+ 收触发, GOUT -> GATE_DRV, CLAMP -> 米勒钳位; 芯片跨 5kV 隔离屏障", 14, 188, 1.15))
texts.append(S.text("[3] EI30 双副边隔离变压器提供浮置 +15V / -5V 栅极电源; 原边接逻辑侧 VCC_ISO_IN", 14, 194, 1.15))
texts.append(S.text("[4] Rg1=10R 控制开通速度, Rg2=2R2 快速关断, DZ1=18V 双向把 Vgs 钳在安全范围", 14, 200, 1.15))
texts.append(S.text("[5] D1(ES1J) 检测漏极退饱和, C1=100pF 消隐, R1 上拉; FAULT 回传光耦待补", 14, 206, 1.15))
texts.append(S.text("[6] R2/C2/D2 吸收关断尖峰; Q1 即主回路 LDLS_Marx.kicad_sch 中该级 SiC MOSFET", 14, 212, 1.15))
texts.append(S.text("安全: 本板浮置于每级电位, PCB 须按 5kV 隔离与 20kV 系统爬电距离专门布局", 14, 218, 1.15))

S.build(OUT, "LDLS_GateDriver_1Stage", SEED, P,
        symbols, wires, labels, texts, shapes, paper="A3", root_uuid=S.ROOT_UUID)
print("Generated:", OUT)
print("  symbols=%d wires/junc=%d labels=%d texts=%d shapes=%d" %
      (len(symbols), len(wires), len(labels), len(texts), len(shapes)))
