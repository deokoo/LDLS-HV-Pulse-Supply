# -*- coding: utf-8 -*-
"""Ideal waveform check for -20 kV / 3 us FWHM pulse."""
import math, csv, os

ROOT = os.path.dirname(os.path.abspath(__file__))
C = 10e-12
V = 20e3
TR = 100e-9
FWHM_TARGET = 3e-6
I = C * V / TR
R = (FWHM_TARGET - TR / 2) / (C * math.log(2))
TAU = R * C

def voltage(t):
    if t < TR:
        return -V * (t / TR)
    return -V * math.exp(-(t - TR) / TAU)

# sample 0..8 us
T_END = 8e-6
DT = 5e-9
ts = [i * DT for i in range(int(T_END / DT) + 1)]
vs = [voltage(t) for t in ts]

# half-max crossings
half = -V / 2
rise_cross = None
fall_cross = None
for i in range(1, len(ts)):
    if vs[i - 1] > half >= vs[i] and rise_cross is None:
        rise_cross = ts[i]
    if vs[i - 1] < half <= vs[i] and fall_cross is None:
        fall_cross = ts[i]
fwhm = fall_cross - rise_cross

# write CSV
with open(os.path.join(ROOT, "LDLS_Neg20kV_waveform.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["time_s", "voltage_V"])
    for t, v in zip(ts, vs):
        w.writerow(["%.9g" % t, "%.3f" % v])

# SVG plot: 900x360, x 0..8us, y 0..-22kV
W, H = 900, 360
m = {"l": 70, "r": 30, "t": 30, "b": 50}
pw, ph = W - m["l"] - m["r"], H - m["t"] - m["b"]

def X(t):
    return m["l"] + t / T_END * pw

def Y(v):
    return m["t"] + (-v) / 22e3 * ph

pts = []
for t, v in zip(ts, vs):
    pts.append("%.2f,%.2f" % (X(t), Y(v)))
polyline = " ".join(pts)

svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">
<rect x="0" y="0" width="{W}" height="{H}" fill="#070d15"/>
<text x="{m['l']}" y="20" fill="#00e5ff" font-family="Consolas,Microsoft YaHei,monospace" font-size="14">LDLS −20 kV 脉冲波形（理想恒流充电 + RC 衰减）</text>
<!-- axes -->
<line x1="{m['l']}" y1="{m['t']}" x2="{m['l']}" y2="{m['t']+ph}" stroke="#4d6b84" stroke-width="1"/>
<line x1="{m['l']}" y1="{m['t']+ph}" x2="{m['l']+pw}" y2="{m['t']+ph}" stroke="#4d6b84" stroke-width="1"/>
<!-- grid 0, -10, -20 kV -->
<line x1="{m['l']}" y1="{Y(0):.2f}" x2="{m['l']+pw}" y2="{Y(0):.2f}" stroke="#24384a" stroke-dasharray="4 4"/>
<line x1="{m['l']}" y1="{Y(-10e3):.2f}" x2="{m['l']+pw}" y2="{Y(-10e3):.2f}" stroke="#ffb547" stroke-dasharray="6 4"/>
<line x1="{m['l']}" y1="{Y(-20e3):.2f}" x2="{m['l']+pw}" y2="{Y(-20e3):.2f}" stroke="#37f5a0" stroke-dasharray="6 4"/>
<text x="12" y="{Y(0)+4:.2f}" fill="#7d92a8" font-size="11">0</text>
<text x="12" y="{Y(-10e3)+4:.2f}" fill="#ffb547" font-size="11">−10 kV</text>
<text x="12" y="{Y(-20e3)+4:.2f}" fill="#37f5a0" font-size="11">−20 kV</text>
<!-- x ticks -->
'''
for us in range(0, 9):
    x = m["l"] + us / 8 * pw
    svg += f'<line x1="{x:.2f}" y1="{m["t"]+ph}" x2="{x:.2f}" y2="{m["t"]+ph+5}" stroke="#4d6b84"/>\n'
    svg += f'<text x="{x-8:.2f}" y="{m["t"]+ph+20}" fill="#7d92a8" font-size="11">{us} µs</text>\n'
svg += f'''<polyline points="{polyline}" fill="none" stroke="#00e5ff" stroke-width="2.5"/>
<!-- FWHM markers -->
<line x1="{X(rise_cross):.2f}" y1="{Y(half):.2f}" x2="{X(fall_cross):.2f}" y2="{Y(half):.2f}" stroke="#ff4d6d" stroke-width="2"/>
<line x1="{X(rise_cross):.2f}" y1="{Y(half)-6:.2f}" x2="{X(rise_cross):.2f}" y2="{Y(half)+6:.2f}" stroke="#ff4d6d" stroke-width="2"/>
<line x1="{X(fall_cross):.2f}" y1="{Y(half)-6:.2f}" x2="{X(fall_cross):.2f}" y2="{Y(half)+6:.2f}" stroke="#ff4d6d" stroke-width="2"/>
<text x="{(X(rise_cross)+X(fall_cross))/2-60:.2f}" y="{Y(half)-10:.2f}" fill="#ff4d6d" font-size="12">FWHM = {fwhm*1e6:.2f} µs</text>
<text x="{m['l']+10}" y="{m['t']+18}" fill="#eaf4ff" font-size="11">I_ref = {I:.1f} A · t_rise = {TR*1e9:.0f} ns · R_dis = {R/1e3:.1f} kΩ · C_load = {C*1e12:.0f} pF</text>
<text x="{m['l']+10}" y="{m['t']+34}" fill="#7d92a8" font-size="11">E = 2.0 mJ · Q = 200 nC · PRR = 100 Hz · P_load = 0.2 W</text>
</svg>'''

with open(os.path.join(ROOT, "LDLS_Neg20kV_waveform.svg"), "w", encoding="utf-8") as f:
    f.write(svg)

print("I_ref =", I, "A")
print("R_dis =", R / 1e3, "kOhm")
print("tau =", TAU * 1e6, "us")
print("FWHM =", fwhm * 1e6, "us")
print("V at 3us =", voltage(3e-6) / 1e3, "kV")
