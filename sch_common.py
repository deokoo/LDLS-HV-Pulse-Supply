# -*- coding: utf-8 -*-
"""
KiCad 9 原理图生成公共库 (网格单位 GU = 1.27mm)。
所有坐标用 GU 整数, 保证落在网格上, 消除 endpoint_off_grid。
引脚偏移已修正为实例坐标系 (库 Y 轴向上 -> 实例 Y 轴向下, 故取负)。
"""
import os, re, uuid

GU = 1.27

def U():
    return str(uuid.uuid4())

def g(n):
    return ("%.4f" % (n * GU)).rstrip("0").rstrip(".")

# 引脚相对偏移, 单位 GU, 实例坐标系 (x 右为正, y 下为正)
PIN = {
    "Device:R":                        {"1": (0, -3), "2": (0, 3)},
    "Device:C":                        {"1": (0, -3), "2": (0, 3)},
    "Device:D":                        {"1": (-3, 0), "2": (3, 0)},
    "Device:D_Zener":                  {"1": (-3, 0), "2": (3, 0)},
    "Transistor_FET:Q_NMOS_DGS":       {"1": (2, -4), "2": (-4, 0), "3": (2, 4)},
    "Device:D_Photo":                  {"1": (-4, 0), "2": (2, 0)},
    "Connector_Generic:Conn_01x02":    {"1": (-4, 0), "2": (-4, 2)},
    "power:VCC":                       {"1": (0, 0)},
    "power:GND":                       {"1": (0, 0)},
    "power:PWR_FLAG":                  {"1": (0, 0)},
    "Driver_FET:STGAP2SCM":            {"1": (-2, -8), "2": (-10, -2), "3": (-10, 2),
                                        "4": (-2, 8), "5": (2, -8), "6": (10, -2),
                                        "7": (10, 2), "8": (2, 8)},
    "Isolator:6N135":                  {"1": (-4, -4), "2": (-6, -2), "3": (-6, 2),
                                        "4": (-4, 4), "5": (6, 4), "6": (6, 2),
                                        "7": (6, -2), "8": (6, -4)},
    "Device:Transformer_1P_2S":        {"1": (-8, -4), "2": (-8, 4), "3": (8, -8),
                                        "4": (8, -2), "5": (8, 2), "6": (8, 8)},
    "Regulator_Linear:AMS1117-3.3":    {"1": (0, 6), "2": (6, 0), "3": (-6, 0)},
}
PINS = {k: list(v.keys()) for k, v in PIN.items()}

def pp(x, y, lib, pin):
    """元件中心 (x,y) 处 lib 符号 pin 脚的绝对坐标 (GU)"""
    dx, dy = PIN[lib][pin]
    return (x + dx, y + dy)

def extract_block(s, start_idx):
    depth = 0
    for i in range(start_idx, len(s)):
        if s[i] == '(':
            depth += 1
        elif s[i] == ')':
            depth -= 1
            if depth == 0:
                return s[start_idx:i + 1]
    raise ValueError("unbalanced parentheses")

def load_lib_block(seed_path, hide_pin_names=True):
    src = open(seed_path, encoding="utf-8").read()
    blk = extract_block(src, src.find("\t(lib_symbols"))
    if not hide_pin_names:
        return blk

    # 已有 pin_names 的: 补 (hide yes)
    def repl(m):
        body = m.group(0)
        if '(hide yes)' in body:
            return body
        idx = body.rfind('\n\t\t\t)')
        return body[:idx] + '\n\t\t\t\t(hide yes)' + body[idx:]
    blk = re.sub(r'\(pin_names\b[\s\S]*?\n\t\t\t\)', repl, blk)

    # 没有 pin_names / pin_numbers 的: 插到 (exclude_from_sim 之前
    parts, pos = [], 0
    for m in re.finditer(r'\n\t\t\(symbol "([^"]+)"', blk):
        parts.append(blk[pos:m.start()])
        nxt = blk.find('\n\t\t(symbol "', m.start() + 10)
        end = nxt if nxt > 0 else len(blk)
        sym = blk[m.start():end]
        ins = sym.find('\n\t\t\t(exclude_from_sim')
        if ins > 0:
            inject = ''
            if '(pin_numbers' not in sym:
                inject += '\n\t\t\t(pin_numbers\n\t\t\t\t(hide yes)\n\t\t\t)'
            elif '(hide yes)' not in sym[sym.find('(pin_numbers'):sym.find('(pin_numbers') + 80]:
                inject += ''
            if '(pin_names' not in sym:
                inject += '\n\t\t\t(pin_names\n\t\t\t\t(offset 0.254)\n\t\t\t\t(hide yes)\n\t\t\t)'
            if inject:
                sym = sym[:ins] + inject + sym[ins:]
        parts.append(sym)
        pos = end
    parts.append(blk[pos:])
    return ''.join(parts)

def sym(lib, ref, val, x, y, fp="", ref_at=None, val_at=None, size=1.0,
        project="LDLS", hide_text=False):
    """生成一个元件实例。ref_at/val_at 为 GU 绝对坐标, 显式控制文字位置避免重叠。"""
    L = ["\t(symbol", '\t\t(lib_id "%s")' % lib,
         "\t\t(at %s %s 0)" % (g(x), g(y)), "\t\t(unit 1)",
         "\t\t(exclude_from_sim no)", "\t\t(in_bom yes)", "\t\t(on_board yes)",
         "\t\t(dnp no)", "\t\t(fields_autoplaced no)", '\t\t(uuid "%s")' % U()]
    if ref_at is None:
        ref_at = (x - 6, y - 2)
    if val_at is None:
        val_at = (x - 6, y + 2)
    for name, txt, (px, py) in [("Reference", ref, ref_at), ("Value", val, val_at)]:
        L.append('\t\t(property "%s" "%s"' % (name, txt))
        L.append("\t\t\t(at %s %s 0.0000)" % (g(px), g(py)))
        hid = "\n\t\t\t\t(hide yes)" if hide_text else ""
        L.append("\t\t\t(effects\n\t\t\t\t(font\n\t\t\t\t\t(size %s %s)\n\t\t\t\t)%s\n\t\t\t\t(justify left)\n\t\t\t)" % (size, size, hid))
        L.append("\t\t)")
    for name, v in [("Footprint", fp), ("Datasheet", "~")]:
        L.append('\t\t(property "%s" "%s"' % (name, v))
        L.append("\t\t\t(at %s %s 0)" % (g(x), g(y)))
        L.append("\t\t\t(effects\n\t\t\t\t(font\n\t\t\t\t\t(size 1.27 1.27)\n\t\t\t\t)\n\t\t\t\t(hide yes)\n\t\t\t)")
        L.append("\t\t)")
    for p in PINS[lib]:
        L.append('\t\t(pin "%s"' % p)
        L.append('\t\t\t(uuid "%s")' % U())
        L.append("\t\t)")
    L.append("\t\t(instances")
    L.append('\t\t\t(project "%s"' % project)
    L.append('\t\t\t\t(path "/%s"' % ROOT_UUID)
    L.append('\t\t\t\t\t(reference "%s")' % ref)
    L.append("\t\t\t\t\t(unit 1)")
    L.append("\t\t\t\t)")
    L.append("\t\t\t)")
    L.append("\t\t)")
    L.append("\t)")
    return "\n".join(L)

ROOT_UUID = "3e09297f-e60e-40ec-a711-8931b718ecdd"

def wire(p1, p2):
    return ('\t(wire\n\t\t(pts\n\t\t\t(xy %s %s) (xy %s %s)\n\t\t)\n'
            '\t\t(stroke\n\t\t\t(width 0)\n\t\t\t(type default)\n\t\t)\n'
            '\t\t(uuid "%s")\n\t)' % (g(p1[0]), g(p1[1]), g(p2[0]), g(p2[1]), U()))

def path(*pts):
    return [wire(pts[i], pts[i + 1]) for i in range(len(pts) - 1)]

def junction(x, y):
    return ('\t(junction\n\t\t(at %s %s)\n\t\t(diameter 0)\n'
            '\t\t(color 0 0 0 0)\n\t\t(uuid "%s")\n\t)' % (g(x), g(y), U()))

def label(text, x, y, size=1.0, justify="left bottom"):
    return ('\t(label "%s"\n\t\t(at %s %s 0)\n'
            '\t\t(effects\n\t\t\t(font\n\t\t\t\t(size %s %s)\n\t\t\t)\n\t\t\t(justify %s)\n\t\t)\n'
            '\t\t(uuid "%s")\n\t)' % (text, g(x), g(y), size, size, justify, U()))

def text(s, x, y, size=1.27, bold=False):
    b = "\n\t\t\t\t(bold yes)" if bold else ""
    return ('\t(text "%s"\n\t\t(exclude_from_sim no)\n\t\t(at %s %s 0.0000)\n'
            '\t\t(effects\n\t\t\t(font\n\t\t\t\t(size %s %s)%s\n\t\t\t)\n\t\t\t(justify left)\n\t\t)\n'
            '\t\t(uuid "%s")\n\t)' % (s, g(x), g(y), size, size, b, U()))

def rect(x1, y1, x2, y2, dashed=True):
    st = "dash" if dashed else "default"
    return ('\t(rectangle\n\t\t(start %s %s)\n\t\t(end %s %s)\n'
            '\t\t(stroke\n\t\t\t(width 0.1524)\n\t\t\t(type %s)\n\t\t)\n'
            '\t\t(fill\n\t\t\t(type none)\n\t\t)\n\t\t(uuid "%s")\n\t)'
            % (g(x1), g(y1), g(x2), g(y2), st, U()))

def line(p1, p2, dashed=True):
    st = "dash" if dashed else "default"
    return ('\t(polyline\n\t\t(pts\n\t\t\t(xy %s %s) (xy %s %s)\n\t\t)\n'
            '\t\t(stroke\n\t\t\t(width 0.1524)\n\t\t\t(type %s)\n\t\t)\n'
            '\t\t(uuid "%s")\n\t)'
            % (g(p1[0]), g(p1[1]), g(p2[0]), g(p2[1]), st, U()))

def build(path_out, title, seed_path, project, symbols, wires, labels, texts,
          shapes=None, paper="A3", root_uuid=ROOT_UUID):
    global ROOT_UUID
    ROOT_UUID = root_uuid
    lib = load_lib_block(seed_path)
    out = ["(kicad_sch", "\t(version 20250114)", '\t(generator "eeschema")',
           '\t(generator_version "9.0")', '\t(uuid "%s")' % root_uuid,
           '\t(paper "%s")' % paper,
           "\t(title_block", '\t\t(title "%s")' % title,
           '\t\t(date "2026-12-08")', '\t\t(rev "B")', "\t)", lib]
    out.extend(shapes or [])
    out.extend(symbols)
    out.extend(wires)
    out.extend(labels)
    out.extend(texts)
    out += ["\t(sheet_instances", '\t\t(path "/"', '\t\t\t(page "1")', "\t\t)",
            "\t)", "\t(embedded_fonts no)", ")", ""]
    open(path_out, "w", encoding="utf-8").write("\n".join(out))
    return path_out
