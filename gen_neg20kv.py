# -*- coding: utf-8 -*-
"""
LDLS -20 kV / 3 us / 100 ns / 100 Hz negative HV pulse source.
Architecture: 16-series SiC constant-current charge + RC decay shaper.
Generates:
  LDLS_Neg20kV_Main.kicad_sch
  LDLS_Neg20kV_StackDetail.kicad_sch
"""
import os
import sch_common as S

ROOT = os.path.dirname(os.path.abspath(__file__))
SEED = os.path.join(ROOT, "LDLS_Neg20kV_seed.kicad_sch")

MAIN_UUID = "b6d9a1d2-6f3e-4a1e-9c2b-1a2b3c4d5e01"
DETAIL_UUID = "b6d9a1d2-6f3e-4a1e-9c2b-1a2b3c4d5e02"

FP = {
    "R_SMD": "Resistor_SMD:R_2512_6332Metric",
    "R_0805": "Resistor_SMD:R_0805_2012Metric",
    "R_THT": "Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P10.16mm_Horizontal",
    "D_THT": "Diode_THT:D_DO-41_SOD81_P10.16mm_Horizontal",
    "C_BIG": "Capacitor_THT:C_Disc_D16.0mm_W5.0mm_P10.00mm",
    "C_SMALL": "Capacitor_THT:C_Disc_D8.0mm_W5.0mm_P7.50mm",
    "C_1206": "Capacitor_SMD:C_1206_3216Metric",
    "SOIC8": "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm",
    "TO263": "Package_TO_SOT_SMD:TO-263-2",
}


def add(symbols, lib, ref, val, x, y, fp="", ref_at=None, val_at=None, size=1.0, project=""):
    symbols.append(S.sym(lib, ref, val, x, y, fp, ref_at, val_at, size, project))


def lab(labels, text, x, y, size=1.0):
    labels.append(S.label(text, x, y, size, "left bottom"))


def txt(texts, s, x, y, size=1.27, bold=False):
    texts.append(S.text(s, x, y, size, bold))


def gnd(symbols, x, y, project, n):
    add(symbols, "power:GND", "#PWR%02d" % n, "GND", x, y,
        ref_at=(x + 2, y + 2), val_at=(x + 2, y + 5), size=0.9, project=project)


def flag(symbols, x, y, project, n, value="PWR_FLAG"):
    add(symbols, "power:PWR_FLAG", "#FLG%02d" % n, value, x, y,
        ref_at=(x + 2, y - 2), val_at=(x + 2, y - 5), size=0.8, project=project)


def vcc(symbols, x, y, net, project, n):
    add(symbols, "power:VCC", "#PWR%02d" % n, net, x, y,
        ref_at=(x + 2, y - 2), val_at=(x + 2, y - 5), size=0.9, project=project)


def build_main():
    S.ROOT_UUID = MAIN_UUID
    P = "LDLS_Neg20kV_Main"
    symbols, wires, labels, texts, shapes = [], [], [], [], []

    txt(texts, "LDLS 负高压脉冲电源 — −20 kV / 3 µs / 100 ns / 100 Hz", 10, 8, 2.0, True)
    txt(texts, "主回路：16 级串联 SiC 恒流充电 + RC 衰减整形（替代原不满足耐压的 Marx 草图）", 10, 14, 1.2)

    shapes += [
        S.rect(10, 22, 78, 105),
        S.rect(84, 22, 196, 105),
        S.rect(202, 22, 322, 125),
        S.rect(10, 112, 196, 214),
        S.rect(202, 132, 322, 224),
    ]
    txt(texts, "[A] 高压供电与本地缓冲", 14, 28, 1.3, True)
    txt(texts, "[B] 串联开关堆栈（详见 StackDetail）", 88, 28, 1.3, True)
    txt(texts, "[C] 负高压输出与脉宽整形", 206, 28, 1.3, True)
    txt(texts, "[D] 控制、隔离与保护", 14, 118, 1.3, True)
    txt(texts, "[E] 时序与关键计算", 206, 138, 1.3, True)

    # [A] -23 kV supply -> R1 -> D1 -> C1 buffer -> GND
    add(symbols, "Device:R", "R1", "100k/5W", 28, 52, FP["R_SMD"], (16, 47), (16, 58), 1.0, P)
    add(symbols, "Device:D", "D1", "30kV/100mA", 50, 52, FP["D_THT"], (42, 45), (42, 61), 1.0, P)
    add(symbols, "Device:C", "C1", "1nF/25kV", 68, 70, FP["C_BIG"], (56, 65), (56, 77), 1.0, P)
    wires += S.path((16, 44), (28, 44), (28, 49))
    wires += S.path((28, 55), (28, 62), (40, 62), (40, 52), (47, 52))
    wires += S.path((53, 52), (68, 52), (68, 67))
    wires += S.path((68, 73), (68, 90))
    wires += S.path((68, 90), (68, 96))
    gnd(symbols, 68, 96, P, 1)
    flag(symbols, 16, 44, P, 1)
    flag(symbols, 68, 90, P, 2)
    shapes.append(S.junction(16, 44))
    shapes.append(S.junction(68, 90))
    lab(labels, "HV_SUPPLY", 16, 44, 0.9)
    lab(labels, "HV_BUF", 68, 52, 0.9)
    txt(texts, "−23 kV DC / ≥10 mA", 16, 36, 1.0)
    txt(texts, "C1 局部储能；20 kV 脉冲不依赖外置电源瞬态响应", 14, 101, 0.95)

    # [B] 16-stage stack block (visual only)
    txt(texts, "S_STACK", 90, 36, 1.5, True)
    txt(texts, "16 × ROHM SCT2750NYTB", 90, 42, 1.1)
    txt(texts, "1700 V / 14 A pulse / Qg 17 nC", 90, 47, 1.0)
    txt(texts, "关断时总耐压 27.2 kV > 23 kV 母线", 90, 52, 1.0)
    for i in range(16):
        x = 90 + i * 6
        shapes.append(S.rect(x, 61, x + 5, 72, dashed=False))
        txt(texts, "Q%d" % (i + 1), x + 0.6, 65, 0.75)
        txt(texts, "1.7k", x + 0.6, 69, 0.65)
    txt(texts, "HV_BUF  →", 84, 66, 0.9)
    txt(texts, "→  VOUT", 186, 66, 0.9)
    txt(texts, "GATE_A…P：16 路光纤同步驱动", 90, 82, 1.0)
    txt(texts, "I_SENSE：母线 10 mΩ 采样", 90, 88, 1.0)
    txt(texts, "FAULT：过流 / 欠压 / 过温 / 联锁", 90, 94, 1.0)

    # [C] output, load, discharge, clamp, sense
    wires += S.path((212, 60), (240, 60))
    wires += S.path((212, 60), (280, 60), (280, 79))
    wires += S.path((212, 60), (303, 60))
    shapes.append(S.junction(212, 60))

    add(symbols, "Device:C", "CL", "10pF 负载", 240, 63, FP["C_SMALL"], (224, 58), (224, 70), 1.0, P)
    add(symbols, "Device:R", "R2", "10mΩ/1W", 240, 82, FP["R_SMD"], (222, 77), (222, 89), 1.0, P)
    wires += S.path((240, 66), (240, 79))
    wires += S.path((240, 85), (240, 96))
    lab(labels, "LAMP_RTN", 240, 66, 0.9)
    gnd(symbols, 240, 96, P, 2)
    txt(texts, "I_SENSE（10 mΩ 采样）", 222, 88, 0.9)

    add(symbols, "Device:R", "RD", "425k/30kV 1%", 280, 82, FP["R_THT"], (258, 77), (258, 89), 1.0, P)
    wires += S.path((280, 85), (280, 96))
    gnd(symbols, 280, 96, P, 3)
    txt(texts, "RD × CL = 4.26 µs", 258, 104, 1.0)
    txt(texts, "计入 100 ns 前沿后 FWHM = 3.00 µs", 258, 110, 0.95)

    add(symbols, "Device:D_Zener", "D2", "22kV TVS/SparkGap", 306, 60, FP["D_THT"], (292, 52), (292, 70), 0.9, P)
    wires += S.path((309, 60), (318, 60), (318, 96))
    gnd(symbols, 318, 96, P, 4)
    txt(texts, "输出保护：22 kV 火花间隙 / TVS", 236, 118, 0.95)

    lab(labels, "VOUT", 212, 60, 1.1)
    txt(texts, "HV_SENSE → 1000:1 补偿分压", 212, 44, 0.9)
    txt(texts, "−20 kV peak", 246, 40, 1.2, True)
    txt(texts, "1000:1 补偿分压 / 20 kV 高压探头", 222, 48, 0.9)
    txt(texts, "负载含电缆寄生，目标 CL_total = 8～12 pF", 222, 122, 0.9)

    # [D] control, isolation, protection (text blocks only)
    shapes += [S.rect(16, 132, 70, 182, dashed=False),
               S.rect(84, 132, 132, 182, dashed=False),
               S.rect(146, 132, 190, 182, dashed=False)]
    txt(texts, "FPGA", 22, 140, 1.4, True)
    txt(texts, "100 Hz 时序", 22, 147, 1.0)
    txt(texts, "I_REF = 2.0 A", 22, 153, 1.0)
    txt(texts, "充电 100 ns", 22, 159, 1.0)
    txt(texts, "故障锁存", 22, 165, 1.0)
    txt(texts, "ADC_V / ADC_I", 22, 171, 1.0)
    txt(texts, "INTERLOCK / HV_ON", 22, 188, 0.9)

    txt(texts, "光纤隔离", 90, 140, 1.3, True)
    txt(texts, "TX → 16 RX", 90, 148, 1.0)
    txt(texts, "GATE_A…P", 90, 155, 1.0)
    txt(texts, "FAULT 回传", 90, 162, 1.0)
    txt(texts, "低抖动触发", 90, 169, 1.0)

    txt(texts, "I_SENSE AMP", 151, 140, 1.2, True)
    txt(texts, "隔离放大", 151, 148, 1.0)
    txt(texts, ">10 MHz BW", 151, 155, 1.0)
    txt(texts, "2 A 量程", 151, 162, 1.0)
    txt(texts, "过流比较", 151, 169, 1.0)
    txt(texts, "控制与功率地隔离；高压侧采样/驱动均经光纤或额定隔离器", 14, 205, 0.95)

    # [E] timing and formulas
    shapes += [
        S.line((210, 160), (314, 160), dashed=False),
        S.line((210, 160), (220, 160), dashed=False),
        S.line((220, 160), (220, 146), dashed=False),
        S.line((220, 146), (230, 146), dashed=False),
        S.line((230, 146), (230, 160), dashed=False),
        S.line((210, 190), (314, 190), dashed=False),
        S.line((210, 190), (220, 190), dashed=False),
        S.line((220, 190), (220, 170), dashed=False),
        S.line((220, 170), (230, 170), dashed=False),
        S.line((230, 170), (250, 176), dashed=False),
        S.line((250, 176), (270, 183), dashed=False),
        S.line((270, 183), (290, 188), dashed=False),
        S.line((290, 188), (314, 190), dashed=False),
    ]
    txt(texts, "I_load", 210, 143, 0.9)
    txt(texts, "2 A / 100 ns", 234, 143, 0.9)
    txt(texts, "Vout", 210, 168, 0.9)
    txt(texts, "−20 kV", 234, 167, 0.9)
    txt(texts, "t=100 ns 关断恒流堆栈", 236, 198, 0.9)
    txt(texts, "RD 放电形成 3 µs ±5% 半高宽", 206, 207, 1.0)
    txt(texts, "E = ½CV² = 2.0 mJ; Q = CV = 200 nC", 206, 214, 0.95)
    txt(texts, "100 Hz 时负载平均功耗 = 0.2 W", 206, 220, 0.95)

    # [F] LDLS lamp interface + ignition confirmation (ref. Energetiq EQ-99 / LDLS)
    shapes.append(S.rect(10, 232, 400, 300))
    txt(texts, "[F] LDLS 灯头接口与点火确认（参考 EQ-99 / Energetiq LDLS）", 14, 238, 1.3, True)

    add(symbols, "Connector_Generic:Conn_01x02", "J1", "LDLS_LAMP", 40, 256, "",
        (44, 250), (44, 263), 0.9, P)
    wires += S.path((36, 256), (30, 256))
    wires += S.path((36, 258), (30, 258))
    lab(labels, "VOUT", 30, 256, 0.9)
    lab(labels, "LAMP_RTN", 30, 258, 0.9)
    txt(texts, "J1：灯头高压接头 2P（带联锁短接环，拔出即禁止 HV_ON）", 14, 270, 0.9)
    txt(texts, "VOUT → 灯电极高端；LAMP_RTN → 灯电极低端（经 R2 10 mΩ 采样到 GND）", 14, 277, 0.9)
    txt(texts, "CL（10 pF）= 灯电极等效电容 + 灯电缆寄生", 14, 284, 0.9)

    # PD1 photodiode: ignition light detection
    add(symbols, "Device:D_Photo", "PD1", "PD 点火光检测", 120, 258, "",
        (104, 250), (104, 266), 0.9, P)
    vcc(symbols, 110, 254, "+3V3", P, 20)
    wires += S.path((110, 254), (110, 258), (116, 258))
    add(symbols, "Device:R", "R_TIA", "10k", 130, 261, "", (127, 255), (127, 266), 0.9, P)
    wires += S.path((122, 258), (130, 258))
    wires += S.path((130, 264), (130, 268))
    vcc(symbols, 130, 268, "GND_LOGIC", P, 21)
    lab(labels, "IGN_PD", 124, 258, 0.9)

    shapes.append(S.rect(146, 246, 214, 282))
    txt(texts, "TIA → 比较器（阈值可调）", 150, 252, 1.0, True)
    txt(texts, "IGN_PD → 比较 → IGN_DET → FPGA", 150, 259, 0.9)
    txt(texts, "点火成功 → 停 HV，LASER_ON 维持", 150, 265, 0.9)
    txt(texts, "失败 → 100 Hz 重试 / FAULT", 150, 271, 0.9)

    notes = [
        "EQ-99（Energetiq / 滨松 LDLS）公开要点：氙灯内两放电电极之间加高压脉冲点燃等离子体，",
        "点燃后高压立即关断，等离子体由连续激光（CW）维持 —— 电极只在点火瞬间工作。",
        "因此本电源常态为单次点火；100 Hz 仅用于点火失败重试 / 老化，不是连续运行。",
        "PD1（紫外光电二极管）检测等离子体发光 → R_TIA → 比较器 → IGN_DET：确认点火成功后",
        "立即关断高压堆栈，由系统置 LASER_ON 维持；连续重试失败则锁存 FAULT。",
        "灯头与控制器分体（EQ-99 灯头 82×86×76 mm / 控制器 106×113×302 mm）：高压电缆尽量短，",
        "屏蔽层单端接机壳；CL_total（灯 + 电缆）控制在 8～12 pF，否则 FWHM 偏离 3 µs。",
    ]
    ny = 246
    for n in notes:
        txt(texts, n, 220, ny, 0.85)
        ny += 6.6

    S.build(os.path.join(ROOT, "LDLS_Neg20kV_Main.kicad_sch"),
            "LDLS -20kV Pulse Main", SEED, P, symbols, wires, labels, texts, shapes,
            paper="A2", root_uuid=MAIN_UUID)


def build_detail():
    S.ROOT_UUID = DETAIL_UUID
    P = "LDLS_Neg20kV_StackDetail"
    symbols, wires, labels, texts, shapes = [], [], [], [], []

    txt(texts, "串联 SiC 开关堆栈 — 单级驱动与均压详图（重复 16 级）", 10, 8, 2.0, True)
    txt(texts, "每级：SCT2750NYTB + 静态均压 + 动态均压 + 光纤隔离栅极驱动", 10, 14, 1.2)
    shapes += [S.rect(10, 22, 120, 150), S.rect(126, 22, 250, 150), S.rect(256, 22, 322, 150)]

    # [1] isolated gate driver
    txt(texts, "[1] 隔离栅极驱动", 14, 28, 1.3, True)
    add(symbols, "Driver_FET:STGAP2SCM", "U1", "STGAP2SCM", 62, 80, FP["SOIC8"],
        (40, 60), (40, 102), 1.0, P)

    # +3V3 logic supply
    vcc(symbols, 50, 64, "+3V3", P, 1)
    wires += S.path((50, 64), (54, 64))
    wires += S.path((54, 64), (60, 64), (60, 72))
    flag(symbols, 54, 64, P, 1)
    shapes.append(S.junction(54, 64))
    # logic GND (named locally to avoid global GND merge in hierarchical project)
    vcc(symbols, 50, 98, "GND_LOGIC", P, 2)
    wires += S.path((50, 98), (54, 98))
    wires += S.path((54, 98), (60, 98), (60, 88))
    flag(symbols, 54, 98, P, 2)
    shapes.append(S.junction(54, 98))
    # IN+ / IN-
    wires += S.path((38, 78), (52, 78))
    flag(symbols, 38, 78, P, 3)
    lab(labels, "PWM_STAGE", 38, 78, 0.9)
    txt(texts, "PWM_STAGE（光纤输入）", 14, 74, 0.9)
    wires += S.path((38, 82), (52, 82))
    wires += S.path((38, 82), (38, 98), (50, 98))
    shapes.append(S.junction(38, 82))
    txt(texts, "IN− → GND_LOGIC", 14, 88, 0.9)
    # +15V / -5V isolated rails
    vcc(symbols, 66, 64, "+15V", P, 3)
    wires += S.path((66, 64), (66, 68))
    wires += S.path((66, 68), (66, 72), (64, 72))
    flag(symbols, 66, 68, P, 4)
    shapes.append(S.junction(66, 68))
    vcc(symbols, 66, 104, "GNDISO", P, 4)
    wires += S.path((66, 104), (66, 96))
    wires += S.path((66, 96), (66, 88), (64, 88))
    flag(symbols, 66, 96, P, 5)
    shapes.append(S.junction(66, 96))
    txt(texts, "GNDISO = −5 V（相对源极）", 14, 108, 0.9)

    # gate resistors and MOSFET
    add(symbols, "Device:R", "RG_ON", "10R", 92, 70, FP["R_0805"], (82, 64), (82, 76), 0.9, P)
    add(symbols, "Device:R", "RG_OFF", "2.2R", 112, 84, FP["R_0805"], (102, 78), (102, 90), 0.9, P)
    add(symbols, "Transistor_FET:Q_NMOS_DGS", "Q1", "SCT2750NYTB", 140, 80, FP["TO263"],
        (124, 58), (124, 104), 1.0, P)

    # GOUT -> RG_ON -> GATE
    wires += S.path((72, 78), (80, 78), (80, 67), (92, 67))
    wires += S.path((92, 73), (92, 80), (136, 80))
    shapes.append(S.junction(112, 80))
    # CLAMP -> GATE
    wires += S.path((72, 82), (78, 82), (78, 80), (136, 80))
    shapes.append(S.junction(136, 80))
    # RG_OFF between GATE and SOURCE
    wires += S.path((112, 81), (112, 80))
    wires += S.path((112, 87), (112, 92), (142, 92))
    shapes.append(S.junction(142, 92))
    # MOSFET drain / source / gate labels
    wires += S.path((142, 76), (142, 72))
    wires += S.path((142, 84), (142, 92))
    lab(labels, "HV_STAGE_IN", 142, 72, 0.9)
    lab(labels, "HV_STAGE_OUT", 142, 92, 0.9)
    txt(texts, "GATE 节点", 118, 76, 0.9)

    # static / dynamic sharing
    add(symbols, "Device:R", "R_BLEED", "1M/2kV", 178, 80, FP["R_SMD"], (164, 72), (164, 90), 0.9, P)
    add(symbols, "Device:C", "C_DYN", "100pF/2kV", 212, 80, FP["C_1206"], (198, 72), (198, 90), 0.9, P)
    wires += S.path((142, 72), (212, 72))
    wires += S.path((142, 92), (212, 92))
    wires += S.path((178, 72), (178, 77))
    wires += S.path((178, 92), (178, 83))
    wires += S.path((212, 72), (212, 77))
    wires += S.path((212, 92), (212, 83))
    for pt in [(142, 72), (178, 72), (212, 72), (142, 92), (178, 92), (212, 92)]:
        shapes.append(S.junction(*pt))

    txt(texts, "GOUT → RG_ON → GATE", 14, 116, 1.0)
    txt(texts, "CLAMP 直接接 GATE，关断时吸收米勒电流", 14, 123, 0.95)
    txt(texts, "每级隔离电源：+15 V / −5 V", 14, 132, 0.95)
    txt(texts, "STGAP2SCM 无 DESAT 引脚", 14, 140, 0.95)

    txt(texts, "[2] 功率开关与动态均压", 130, 28, 1.3, True)
    txt(texts, "R_BLEED：静态均压，承受 23 kV/16 ≈ 1.44 kV", 130, 112, 0.95)
    txt(texts, "C_DYN：动态均压，抑制级间 dv/dt 不均", 130, 120, 0.95)
    txt(texts, "关断尖峰由主回路 RCD 吸收；本级需低寄生布局", 130, 128, 0.95)
    txt(texts, "Q1 脉冲电流 2 A，14 A 额定脉冲裕量充足", 130, 137, 0.95)

    txt(texts, "[3] 单级 BOM 与设计约束", 260, 28, 1.3, True)
    notes = [
        "Q1   SCT2750NYTB  1700 V / 14 A",
        "U1   STGAP2SCM   4 A / 1700 V 隔离",
        "RG_ON   10 Ω",
        "RG_OFF  2.2 Ω",
        "R_BLEED 1 MΩ / 2 kV",
        "C_DYN   100 pF / 2 kV",
        "VGS    +18 V / −5 V",
        "16 级合计关断耐压 27.2 kV",
        "",
        "注意：",
        "• 每级驱动板浮置，禁止共地。",
        "• 16 路触发抖动需 <5 ns。",
        "• 光纤负责信号隔离与抗 EMI。",
        "• 过流由母线 shunt + 外部",
        "  比较器实现，不依赖驱动 DESAT。",
        "• 本图为原理设计，PCB 须做",
        "  20 kV 爬电/绝缘/局部放电评审。",
    ]
    y = 38
    for n in notes:
        txt(texts, n, 260, y, 0.9)
        y += 6

    S.build(os.path.join(ROOT, "LDLS_Neg20kV_StackDetail.kicad_sch"),
            "LDLS -20kV Stack Detail", SEED, P, symbols, wires, labels, texts, shapes,
            paper="A3", root_uuid=DETAIL_UUID)


if __name__ == "__main__":
    build_main()
    build_detail()
    print("generated LDLS_Neg20kV_Main.kicad_sch")
    print("generated LDLS_Neg20kV_StackDetail.kicad_sch")
