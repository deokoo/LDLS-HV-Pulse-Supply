# -*- coding: utf-8 -*-
"""
LDLS -20 kV PCB re-draw (Rev C, Energetiq EQ-99 reference style: modular / separated).

Outputs:
  LDLS_Neg20kV_Stage.kicad_pcb  -- single stack-stage module (16x series, 1.44 kV each)
  LDLS_Neg20kV_Main.kicad_pcb   -- HV main board (bus cap, charge diode, RC shaper, lamp I/F,
                                   PD ignition detect, isolated control header)

Run with KiCad's bundled python (pcbnew):
  "D:/Program Files/KiCad/10.0/bin/python.exe" gen_pcb_v2.py
"""
import os
import pcbnew

HERE = r"C:/Users/admin/WorkBuddy/2026-12-08-16-07-18"
FP_DIR = r"D:/Program Files/KiCad/10.0/share/kicad/footprints"
MM = pcbnew.FromMM
NM = 1000000.0

F_CU = pcbnew.F_Cu
B_CU = pcbnew.B_Cu
F_SILK = pcbnew.F_SilkS
F_FAB = pcbnew.F_Fab
EDGE = pcbnew.Edge_Cuts


def P(x, y):
    return pcbnew.VECTOR2I(int(MM(x)), int(MM(y)))


class PCB:
    def __init__(self, w, h, title, rev="C"):
        self.b = pcbnew.BOARD()
        tb = self.b.GetTitleBlock()
        tb.SetTitle(title)
        tb.SetRevision(rev)
        tb.SetCompany("LDLS project")
        self.w, self.h = w, h
        self.nets = {}
        self.pads = {}
        self.fps = {}

    # ---- nets -------------------------------------------------------
    def net(self, name):
        if name not in self.nets:
            ni = pcbnew.NETINFO_ITEM(self.b, name)
            self.b.Add(ni)
            self.nets[name] = ni
        return self.nets[name]

    # ---- board outline / cutouts -----------------------------------
    def outline(self, pts=None, width=0.15, layer=EDGE):
        pts = pts or [(0, 0), (self.w, 0), (self.w, self.h), (0, self.h)]
        for i in range(len(pts)):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % len(pts)]
            self.line(x1, y1, x2, y2, w=width, layer=layer)

    def cutout(self, x1, y1, x2, y2, width=0.1):
        self.outline([(x1, y1), (x2, y1), (x2, y2), (x1, y2)], width=width)

    def line(self, x1, y1, x2, y2, w=0.15, layer=F_SILK):
        s = pcbnew.PCB_SHAPE(self.b)
        s.SetShape(pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(P(x1, y1))
        s.SetEnd(P(x2, y2))
        s.SetLayer(layer)
        s.SetWidth(MM(w))
        self.b.Add(s)
        return s

    # ---- footprints -------------------------------------------------
    def fp(self, lib, name, ref, value, x, y, rot=0, netmap=None):
        fp = pcbnew.FootprintLoad(os.path.join(FP_DIR, lib + ".pretty"), name)
        if fp is None:
            raise RuntimeError("footprint not found: %s/%s" % (lib, name))
        fp.SetReference(ref)
        fp.SetValue(value)
        fp.SetPosition(P(x, y))
        if rot:
            fp.SetOrientationDegrees(rot)
        # ref / value fields are replaced by explicit silkscreen text (clean, no overlap)
        fp.Reference().SetVisible(False)
        fp.Value().SetVisible(False)
        for pad in fp.Pads():
            num = pad.GetNumber()
            if netmap and num in netmap and netmap[num]:
                pad.SetNet(self.net(netmap[num]))
            p = pad.GetPosition()
            self.pads[(ref, num)] = (p.x / NM, p.y / NM)
        self.b.Add(fp)
        self.fps[ref] = fp
        return fp

    def pad(self, ref, num):
        return self.pads[(ref, num)]

    # Move footprint silkscreen items that intersect a rectangle to F.Fab
    # (keeps DRC clean where a milled slot passes under a component body).
    def strip_silk(self, fp, x1, y1, x2, y2, layer=F_SILK):
        for it in fp.GraphicalItems():
            if it.GetLayer() != layer:
                continue
            bb = it.GetBoundingBox()
            l, r = bb.GetLeft() / NM, bb.GetRight() / NM
            t, bo = bb.GetTop() / NM, bb.GetBottom() / NM
            if r >= x1 and l <= x2 and bo >= y1 and t <= y2:
                it.SetLayer(F_FAB)

    # Free x-intervals (no silkscreen) inside a horizontal band [y1, y2] between xmin..xmax
    def silk_free_x(self, y1, y2, xmin, xmax, margin=1.2):
        blocked = []
        for fp in self.b.GetFootprints():
            for it in fp.GraphicalItems():
                if it.GetLayer() != F_SILK:
                    continue
                bb = it.GetBoundingBox()
                t, bo = bb.GetTop() / NM, bb.GetBottom() / NM
                if bo >= y1 and t <= y2:
                    blocked.append((bb.GetLeft() / NM - margin, bb.GetRight() / NM + margin))
        blocked.sort()
        merged = []
        for a, c in blocked:
            if merged and a <= merged[-1][1]:
                merged[-1][1] = max(merged[-1][1], c)
            else:
                merged.append([a, c])
        free, cur = [], xmin
        for a, c in merged:
            if a > cur:
                free.append((cur, min(a, xmax)))
            cur = max(cur, c)
        if cur < xmax:
            free.append((cur, xmax))
        return [(a, c) for a, c in free if c - a >= 2.5]

    # ---- tracks / vias ---------------------------------------------
    def track(self, net, pts, w=0.3, layer=F_CU):
        ni = self.net(net) if isinstance(net, str) else net
        for i in range(len(pts) - 1):
            a, b = pts[i], pts[i + 1]
            if abs(a[0] - b[0]) < 1e-6 and abs(a[1] - b[1]) < 1e-6:
                continue
            t = pcbnew.PCB_TRACK(self.b)
            t.SetStart(P(*a))
            t.SetEnd(P(*b))
            t.SetWidth(MM(w))
            t.SetLayer(layer)
            t.SetNet(ni)
            self.b.Add(t)

    def via(self, net, x, y, d=0.8, drill=0.4):
        ni = self.net(net) if isinstance(net, str) else net
        v = pcbnew.PCB_VIA(self.b)
        v.SetPosition(P(x, y))
        v.SetWidth(MM(d))
        v.SetDrill(MM(drill))
        v.SetLayerPair(F_CU, B_CU)
        v.SetNet(ni)
        self.b.Add(v)

    # ---- text (left-bottom anchor, ASCII only) -----------------------
    def text(self, s, x, y, size=1.0, layer=F_SILK, angle=0, thickness=None, bold=False):
        t = pcbnew.PCB_TEXT(self.b)
        t.SetText(s)
        t.SetPosition(P(x, y))
        t.SetLayer(layer)
        t.SetTextSize(pcbnew.VECTOR2I(int(MM(size)), int(MM(size))))
        t.SetTextThickness(MM(thickness if thickness else size * (0.2 if bold else 0.14)))
        t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_LEFT)
        t.SetVertJustify(pcbnew.GR_TEXT_V_ALIGN_CENTER)
        if angle:
            t.SetTextAngle(pcbnew.EDA_ANGLE(angle, pcbnew.DEGREES_T))
        self.b.Add(t)
        return t

    # ---- zone -------------------------------------------------------
    def zone(self, net, layer, pts, clearance=0.4, min_width=0.25, pad_conn=None):
        ni = self.net(net)
        z = pcbnew.ZONE(self.b)
        z.SetLayer(layer)
        z.SetNet(ni)
        o = z.Outline()
        o.NewOutline()
        for (x, y) in pts:
            o.Append(pcbnew.VECTOR2I(int(MM(x)), int(MM(y))))
        z.SetLocalClearance(MM(clearance))
        z.SetMinThickness(MM(min_width))
        if pad_conn is not None:
            z.SetPadConnection(pad_conn)
        self.b.Add(z)
        return z

    def fill(self):
        filler = pcbnew.ZONE_FILLER(self.b)
        filler.Fill(self.b.Zones())

    def save(self, name):
        path = os.path.join(HERE, name)
        pcbnew.SaveBoard(path, self.b)
        print("saved", path)
        return path


# =====================================================================
#  Board 1 : single stage module  (one of 16 in series, 1.44 kV / step)
# =====================================================================
def build_stage():
    W, H = 70.0, 50.0
    b = PCB(W, H, "LDLS -20kV Stage Module (1 of 16 series stack)")

    N_3V3 = "+3V3"
    N_GNDL = "GND_LOGIC"
    N_PWM = "/Stack Detail/PWM_STAGE"
    N_15V = "+15V"
    N_GNDISO = "GNDISO"
    N_GOUT = "Net-(U1-GOUT)"
    N_GATE = "Net-(Q1-G)"
    N_D = "/Stack Detail/HV_STAGE_IN"
    N_S = "/Stack Detail/HV_STAGE_OUT"

    b.outline()

    for i, (hx, hy) in enumerate([(4, 4), (66, 4), (4, 46), (66, 46)]):
        b.fp("MountingHole", "MountingHole_2.2mm_M2", "H%d" % (i + 1), "M2", hx, hy)

    # galvanic barrier slot: logic domain (left) <-> isolated 1.44 kV domain (right)
    b.cutout(21.3, 14.0, 22.7, 36.0)

    # ---- components -------------------------------------------------
    U1 = b.fp("Package_SO", "SOIC-8_3.9x4.9mm_P1.27mm", "U1", "STGAP2SCM", 22, 25, 0,
              {"1": N_3V3, "2": N_PWM, "3": N_GNDL, "4": N_GNDL,
               "5": N_15V, "6": N_GOUT, "7": N_GATE, "8": N_GNDISO})
    # U1 silkscreen is drawn manually on both sides of the slot (body outline removed)
    b.strip_silk(U1, 18.0, 20.0, 26.0, 30.0)

    b.fp("Connector_PinHeader_2.54mm", "PinHeader_1x03_P2.54mm_Vertical", "J1", "CTRL", 8, 22, 0,
         {"1": N_3V3, "2": N_PWM, "3": N_GNDL})

    b.fp("Connector_PinHeader_2.54mm", "PinHeader_1x02_P2.54mm_Vertical", "J2", "ISO_PWR", 26, 40, 0,
         {"1": N_15V, "2": N_GNDISO})

    b.fp("Resistor_SMD", "R_0805_2012Metric", "RG_ON", "10R", 34, 26.5, 0,
         {"1": N_GOUT, "2": N_GATE})
    b.fp("Resistor_SMD", "R_0805_2012Metric", "RG_OFF", "2.2R", 40, 29, 0,
         {"1": N_GATE, "2": N_S})

    # Q1: symbol pins 1=D 2=G 3=S  ->  TO-263-2 pads 1=G 2=tab(D) 3=S
    b.fp("Package_TO_SOT_SMD", "TO-263-2", "Q1", "SCT2750NYTB", 52, 25, 0,
         {"1": N_GATE, "2": N_D, "3": N_S})

    b.fp("Resistor_SMD", "R_2512_6332Metric", "R_BLEED", "1M/2kV", 64, 30, 90,
         {"1": N_S, "2": N_D})
    b.fp("Capacitor_SMD", "C_1206_3216Metric", "C_DYN", "100pF/2kV", 64, 16, 90,
         {"1": N_D, "2": N_S})

    b.fp("Connector_Wire", "SolderWire-1.5sqmm_1x01_D1.7mm_OD3.9mm",
         "P1", "HV_IN", 52, 9, 0, {"1": N_D})
    b.fp("Connector_Wire", "SolderWire-1.5sqmm_1x01_D1.7mm_OD3.9mm",
         "P2", "HV_OUT", 44.35, 41, 0, {"1": N_S})

    pad = b.pad

    # ---- routing : logic side (F.Cu) --------------------------------
    b.track(N_3V3, [pad("J1", "1"), (15.5, 22), (16.59, 23.09), pad("U1", "1")])
    b.track(N_PWM, [(8, 24.54), (16, 24.54), (16, 24.36), pad("U1", "2")])
    b.track(N_GNDL, [pad("J1", "3"), (12, 27.08), (13.44, 25.64), pad("U1", "3")])
    b.track(N_GNDL, [(15, 25.64), (15, 26.91), pad("U1", "4")])

    # ---- routing : isolated side (right of slot) ---------------------
    b.track(N_15V, [pad("U1", "5"), (24.48, 33), (26, 34.52), pad("J2", "1")], w=0.35)
    b.track(N_GNDISO, [pad("U1", "8"), (26.5, 23.09)], w=0.35)
    b.via(N_GNDISO, 26.5, 23.09)
    b.track(N_GNDISO, [(26.5, 23.09), (26.5, 36), (29, 38.5), (29, 42.54), pad("J2", "2")],
            w=0.35, layer=B_CU)

    b.track(N_GOUT, [pad("U1", "6"), (27.5, 25.64), (28.36, 26.5), pad("RG_ON", "1")], w=0.35)
    b.track(N_GATE, [pad("U1", "7"), (38, 24.36), (39.9, 22.46), pad("Q1", "1")], w=0.35)
    b.track(N_GATE, [pad("RG_ON", "2"), (36.3, 26.5), (36.3, 24.36)], w=0.35)
    b.track(N_GATE, [(39.09, 29), (37.5, 29), (37.5, 24.36)], w=0.35)
    b.track(N_S, [pad("RG_OFF", "2"), (44.35, 29), pad("Q1", "3")], w=0.35)

    # ---- HV_STAGE_IN (drain = tab) ----------------------------------
    b.track(N_D, [pad("P1", "1"), (52, 20)], w=0.6)
    b.track(N_D, [pad("C_DYN", "1"), (60, 17.48), (60, 22), (56, 22)], w=0.6)
    b.track(N_D, [pad("R_BLEED", "2"), (57, 27.04)], w=0.6)

    # ---- HV_STAGE_OUT (source) --------------------------------------
    b.track(N_S, [pad("Q1", "3"), (44.35, 36), (67, 36), (67, 14.52), pad("C_DYN", "2")], w=0.6)
    b.track(N_S, [(64, 36), (64, 32.96), pad("R_BLEED", "1")], w=0.6)
    b.track(N_S, [(44.35, 36), pad("P2", "1")], w=0.6)

    # ---- silkscreen (ASCII, >= 0.8 mm, left anchored) ------------------
    b.text("LDLS -20kV STAGE MODULE  Rev C", 2.5, 6.3, size=1.3, bold=True)
    b.text("1 of 16 in series  (1.44 kV/step)", 2.5, 9.6, size=0.9)
    b.text("ISOLATION BARRIER", 13.0, 12.4, size=0.8, bold=True)
    b.text("U1 STGAP2SCM", 8.5, 19.8, size=0.9)
    b.text("J1 CTRL 3V3/PWM/GND", 1.5, 32.0, size=0.8)
    b.text("ISO SIDE (floating 1.44 kV)", 24.5, 14.6, size=0.8)
    b.text("J2 ISO 15V/GNDISO", 9.0, 45.4, size=0.8)
    b.text("Q1 SCT2750NYTB", 43.0, 31.5, size=0.9)
    b.text("P1 HV_IN (D)", 40.0, 3.6, size=0.8)
    b.text("P2 HV_OUT (S)", 24.0, 47.8, size=0.8)
    b.text("RG_ON/RG_OFF", 29.0, 34.6, size=0.8)
    b.text("R_BLEED / C_DYN", 51.0, 47.4, size=0.8)

    return b


# =====================================================================
#  Board 2 : HV main board (EQ-99 style: HV section / LV control section)
# =====================================================================
def build_main():
    W, H = 200.0, 100.0
    b = PCB(W, H, "LDLS -20kV Main Board (HV pulseformer + lamp I/F + PD detect)")

    N_HVS = "/Main Power/HV_SUPPLY"
    N_D1K = "Net-(D1-K)"
    N_BUF = "/Main Power/HV_BUF"
    N_VOUT = "/Main Power/VOUT"
    N_GND = "GND"
    N_RTN = "/Main Power/LAMP_RTN"
    N_IGN = "/Main Power/IGN_PD"
    N_3V3 = "+3V3"
    N_GL = "GND_LOGIC"

    b.outline()
    for i, (hx, hy) in enumerate([(5, 5), (195, 5), (5, 95), (195, 95)]):
        b.fp("MountingHole", "MountingHole_3.2mm_M3", "H%d" % (i + 1), "M3", hx, hy)

    # ---------------- HV zone : -23 kV chain (left column) ------------
    # NOTE: THT footprints have their origin on pin 1; rot 270 puts pin 2 below pin 1
    b.fp("Connector_Wire", "SolderWire-1.5sqmm_1x01_D1.7mm_OD3.9mm",
         "P_HV", "-23kV IN", 16, 24, 0, {"1": N_HVS})
    b.fp("Resistor_SMD", "R_2512_6332Metric", "R1", "100k/5W", 16, 38, 270,
         {"1": N_HVS, "2": N_D1K})
    b.fp("Diode_THT", "D_DO-41_SOD81_P10.16mm_Horizontal", "D1", "30kV/100mA", 16, 45, 270,
         {"1": N_D1K, "2": N_BUF})
    b.fp("Capacitor_THT", "C_Disc_D16.0mm_W5.0mm_P10.00mm", "C1", "1nF/25kV", 16, 60.5, 270,
         {"1": N_BUF, "2": N_GND})
    b.fp("Connector_Wire", "SolderWire-1.5sqmm_1x01_D1.7mm_OD3.9mm",
         "P_STK", "STACK_IN", 40, 60, 0, {"1": N_BUF})

    # ---------------- HV zone : VOUT pulseformer (middle) -------------
    b.fp("Connector_Wire", "SolderWire-1.5sqmm_1x01_D1.7mm_OD3.9mm",
         "P_OUT", "STACK_OUT", 84, 30, 0, {"1": N_VOUT})
    b.fp("Diode_THT", "D_DO-41_SOD81_P10.16mm_Horizontal", "D2", "22kV TVS/GAP", 90, 59, 270,
         {"1": N_VOUT, "2": N_GND})
    b.fp("Connector_Wire", "SolderWire-1.5sqmm_1x02_P7.8mm_D1.7mm_OD3.9mm",
         "J1", "LDLS_LAMP", 108, 60.3, 270, {"1": N_VOUT, "2": N_RTN})
    b.fp("Capacitor_THT", "C_Disc_D8.0mm_W5.0mm_P7.50mm", "CL", "10pF", 122, 60.75, 270,
         {"1": N_VOUT, "2": N_RTN})
    b.fp("Resistor_THT", "R_Axial_DIN0207_L6.3mm_D2.5mm_P10.16mm_Horizontal", "RD",
         "425k/30kV", 138, 59, 270, {"1": N_VOUT, "2": N_GND})
    b.fp("Resistor_SMD", "R_2512_6332Metric", "R2", "10mOhm", 108, 84, 270,
         {"1": N_RTN, "2": N_GND})

    # ---------------- LV control section (right) ----------------------
    b.fp("Connector_PinHeader_2.54mm", "PinHeader_1x03_P2.54mm_Vertical", "J3",
         "CTRL: 3V3/GL/IGN", 168, 64, 0,
         {"1": N_3V3, "2": N_GL, "3": N_IGN})
    b.fp("Diode_SMD", "D_1206_3216Metric", "PD1", "PD_IGN", 186, 64, 0,
         {"1": N_3V3, "2": N_IGN})
    b.fp("Resistor_SMD", "R_0805_2012Metric", "R_TIA", "10k", 186, 74, 0,
         {"1": N_IGN, "2": N_GL})

    # ---------------- HV creepage barrier (milled slot) ----------------
    # footprint silk crossing the barrier line is moved to F.Fab, then the slot is cut
    for ref in ("C1", "D2", "J1", "CL", "RD"):
        b.strip_silk(b.fps[ref], 0.0, 63.3, 200.0, 65.7)
    for (a, c) in b.silk_free_x(63.3, 65.7, 8.0, 156.0, margin=1.0):
        b.cutout(a, 64.0, c, 65.0)

    pad = b.pad

    # debug dump (used while tuning orientations)
    for k in sorted(b.pads):
        print("  pad %-4s %-2s  (%7.2f, %6.2f)" % (k[0], k[1], b.pads[k][0], b.pads[k][1]))

    # ---------------- routing : -23 kV chain --------------------------
    b.track(N_HVS, [pad("P_HV", "1"), pad("R1", "1")], w=1.0)
    b.track(N_D1K, [pad("R1", "2"), pad("D1", "1")], w=1.0)
    b.track(N_BUF, [pad("D1", "2"), pad("C1", "1")], w=1.0)
    b.track(N_BUF, [(16, 57.8), (40, 57.8), pad("P_STK", "1")], w=1.0)

    # ---------------- routing : VOUT bus + shaper ----------------------
    b.track(N_VOUT, [pad("P_OUT", "1"), (84, 52), (138, 52)], w=1.0)
    b.track(N_VOUT, [(90, 52), pad("D2", "1")], w=1.0)
    b.track(N_VOUT, [(108, 52), pad("J1", "1")], w=1.0)
    b.track(N_VOUT, [(122, 52), pad("CL", "1")], w=1.0)
    b.track(N_VOUT, [(138, 52), pad("RD", "1")], w=1.0)

    # ---------------- routing : LAMP_RTN / GND -------------------------
    b.track(N_RTN, [pad("J1", "2"), (108, 71.5), (122, 71.5), pad("CL", "2")], w=0.8)
    b.track(N_RTN, [(108, 71.5), pad("R2", "1")], w=0.8)
    b.track(N_GND, [pad("C1", "2"), (16, 76)], w=0.8)
    b.track(N_GND, [pad("D2", "2"), (90, 74)], w=0.8)
    b.track(N_GND, [pad("RD", "2"), (138, 74)], w=0.8)
    b.track(N_GND, [pad("R2", "2"), (108, 90)], w=0.8)

    # ---------------- routing : control section ------------------------
    b.track(N_3V3, [pad("J3", "1"), pad("PD1", "1")], w=0.3)
    b.track(N_IGN, [pad("J3", "3"), (172, 69.08), (172, 74), (180, 74), pad("R_TIA", "1")], w=0.3)
    p1 = pad("PD1", "2")
    b.track(N_IGN, [(p1[0], p1[1]), (p1[0], 70), (180, 70), (180, 74)], w=0.3)

    # ---------------- copper pours -------------------------------------
    # GND plane (chassis / stack return) : bottom band
    b.zone(N_GND, F_CU, [(8, 73.0), (156, 73.0), (156, 93.5), (8, 93.5)], clearance=0.4)
    # GND_LOGIC island : control section
    b.zone(N_GL, F_CU, [(163, 57.5), (194.5, 57.5), (194.5, 92), (163, 92)], clearance=0.35)

    # ---------------- silkscreen (labels placed clear of pads / slot) ----

    b.text("LDLS -20kV MAIN BOARD  (EQ-99 style modular)  Rev C", 8, 6.2, size=1.6, bold=True)
    b.text("HV: -23 kV bus + -20 kV / 3 us RC shaper    |    LV: PD ignition detect / control",
           8, 10.4, size=0.9)
    b.text("P_HV  -23kV IN", 20.5, 24.0, size=0.9)
    b.text("R1 100k/5W", 19.5, 38.0, size=0.9)
    b.text("D1 30kV/100mA", 19.5, 46.0, size=0.9)
    b.text("HV_BUF", 19.0, 55.6, size=0.9)
    b.text("STACK_IN (to 16-stage stack)", 43.0, 57.8, size=0.9)
    b.text("STACK_OUT  -> VOUT", 87.5, 30.0, size=0.9)
    b.text("DANGER: -20 kV PULSE", 84.0, 42.0, size=1.2, bold=True)
    b.text("VOUT -20kV / 3us", 94.0, 48.6, size=0.9)
    b.text("D2 22kV CLAMP", 78.0, 55.2, size=0.8)
    b.text("J1 LDLS LAMP", 96.8, 55.2, size=0.8)
    b.text("CL 10pF", 111.0, 55.2, size=0.8)
    b.text("RD 425k/30kV", 125.5, 55.2, size=0.8)
    b.text("R2 10mOhm (I_SENSE)", 110.0, 84.0, size=0.8)
    b.text("LAMP_RTN", 110.0, 77.4, size=0.8)
    b.text("GND  (chassis / stack return, star point at PSU entry)", 24.0, 80.0, size=0.8)
    b.text("CONTROL 3V3 / GND_LOGIC", 164.0, 54.2, size=0.9, bold=True)
    b.text("J3: 1=+3V3 2=GND_LOGIC 3=IGN_PD", 165.0, 90.0, size=0.8)
    b.text("PD1 (Xe plasma light)", 174.0, 61.0, size=0.8)
    b.text("R_TIA 10k", 176.0, 77.0, size=0.8)
    b.text("NOTES:", 132.0, 28.0, size=0.9, bold=True)
    b.text("1. RD 425k/30kV: 6 x HV resistor string in oil/silicone (60 mm creepage)", 132.0, 31.5, size=0.8)
    b.text("2. J1 lamp cable: 20 kV silicone wire; keep lamp head separate (EQ-99)", 132.0, 34.5, size=0.8)
    b.text("3. PD1 sees Xe plasma light -> IGN_PD -> comparator -> FPGA; HV off after ignition", 132.0, 37.5, size=0.8)
    b.text("4. GND_LOGIC joins GND at one star point only (no DC current in PCB)", 132.0, 40.5, size=0.8)
    b.text("5. Slots between HV and GND islands increase creepage; 20 kV needs potting/air review",
           132.0, 43.5, size=0.8)

    return b


if __name__ == "__main__":
    stage = build_stage()
    stage.save("LDLS_Neg20kV_Stage.kicad_pcb")
    main = build_main()
    main.fill()
    main.save("LDLS_Neg20kV_Main.kicad_pcb")
