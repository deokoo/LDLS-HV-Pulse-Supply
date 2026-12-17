#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""从 KiCad 网表离线生成 PCB：解析 comp/net → 加载真实封装 → 布局 → 保存 .kicad_pcb。"""
import re, os, sys, math
import pcbnew as pcb

HERE = r"C:/Users/admin/WorkBuddy/2026-12-08-16-07-18"
NETFILE = os.path.join(HERE, "LDLS_Neg20kV_fresh.net")
OUTFILE = os.path.join(HERE, "LDLS_Neg20kV_PCB.kicad_pcb")
FP_DIR = r"D:/Program Files/KiCad/10.0/share/kicad/footprints"

def parse_net(path):
    s = open(path, encoding='utf-8').read()
    # components
    comps = []
    for m in re.finditer(r'\(comp\s*\n\s*\(ref "([^"]+)"\)\s*\n\s*\(value "([^"]*)"\).*?\(footprint "([^"]+)"\)', s, re.S):
        comps.append({'ref': m.group(1), 'value': m.group(2), 'fp': m.group(3)})
    # nets: (net (code "N") (name "...") ... (node (ref "X")(pin "P") ...)* )
    nets = []
    for m in re.finditer(r'\(net\s*\n\s*\(code "(\d+)"\)\s*\n\s*\(name "([^"]*)"\)(.*?)(?=\n\t\t\(net\s|\n\t\)|\Z)', s, re.S):
        code, name, body = m.group(1), m.group(2), m.group(3)
        nodes = re.findall(r'\(node\s*\n\s*\(ref "([^"]+)"\)\s*\n\s*\(pin "([^"]+)"\)', body)
        nets.append({'code': code, 'name': name, 'nodes': nodes})
    return comps, nets

def main():
    comps, nets = parse_net(NETFILE)
    print(f"元件 {len(comps)} 网络 {len(nets)}")
    for c in comps: print("  ", c['ref'], c['value'], c['fp'])

    board = pcb.BOARD()

    # 网络表
    netinfo = {}
    for n in nets:
        ni = pcb.NETINFO_ITEM(board, n['name'])
        board.Add(ni)
        netinfo[n['name']] = ni
    board.Add(pcb.NETINFO_ITEM(board, ""))

    # ref -> footprint
    ref2fp = {}
    placed = []
    for c in comps:
        lib, name = c['fp'].split(':', 1) if ':' in c['fp'] else ('', c['fp'])
        fp = pcb.FootprintLoad(os.path.join(FP_DIR, lib + '.pretty'), name)
        if fp is None:
            print("  !! 封装加载失败", c['ref'], c['fp']); continue
        fp.SetReference(c['ref'])
        fp.SetValue(c['value'])
        # 设每个焊盘网络
        for pad in fp.Pads():
            pnum = pad.GetNumber()
            for n in nets:
                if any(r == c['ref'] and p == pnum for r, p in n['nodes']):
                    pad.SetNet(netinfo[n['name']]); break
        board.Add(fp)
        ref2fp[c['ref']] = fp
        placed.append(c['ref'])

    # 网格布局：按元件数排布，间距足够
    n = len(placed)
    cols = max(1, math.ceil(math.sqrt(n * 1.6)))
    mm = pcb.FromMM
    x0, y0, pitch = 30.0, 30.0, 14.0
    for i, ref in enumerate(placed):
        fp = ref2fp[ref]
        x = x0 + (i % cols) * pitch
        y = y0 + (i // cols) * pitch
        fp.SetPosition(pcb.VECTOR2I(mm(x), mm(y)))

    # 板框矩形
    cols_used = cols
    rows = math.ceil(n / cols)
    w = x0 * 2 + cols_used * pitch
    h = y0 * 2 + rows * pitch
    for (x1,y1),(x2,y2) in [((10,10),(w,10)),((w,10),(w,h)),((w,h),(10,h)),((10,h),(10,10))]:
        seg = pcb.PCB_SHAPE(board)
        seg.SetShape(pcb.SHAPE_T_SEGMENT)
        seg.SetStart(pcb.VECTOR2I(mm(x1), mm(y1)))
        seg.SetEnd(pcb.VECTOR2I(mm(x2), mm(y2)))
        seg.SetLayer(pcb.Edge_Cuts)
        seg.SetWidth(mm(0.1))
        board.Add(seg)

    pcb.SaveBoard(OUTFILE, board)
    print("saved", OUTFILE, "board mm", w, h)

if __name__ == '__main__':
    main()
