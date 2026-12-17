#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""手动微调重叠的位号丝印到空白区域。"""
import pcbnew as pcb
import os
P = r"C:/Users/admin/WorkBuddy/2026-12-08-16-07-18/LDLS_Neg20kV.kicad_pcb"
b = pcb.LoadBoard(P)
mm = pcb.FromMM
# 目标位号 -> 新位置(mm)。移到器件上方/下方空白处，避开相邻丝印
targets = {
    'D1': (80.0, 37.5),
    'D2': (77.0, 72.5),
    'RD': (80.0, 76.0),
}
for fp in b.GetFootprints():
    r = fp.GetReference()
    if r in targets:
        x, y = targets[r]
        ref = fp.Reference()
        ref.SetPosition(pcb.VECTOR2I(mm(x), mm(y)))
        ref.SetTextAngle(pcb.EDA_ANGLE(0, pcb.DEGREES_T))
        ref.SetTextSize(pcb.VECTOR2I(mm(1.0), mm(1.0)))
        ref.SetVisible(True)
        print('moved', r, x, y)
pcb.SaveBoard(P, b)
print('saved', os.path.basename(P))
