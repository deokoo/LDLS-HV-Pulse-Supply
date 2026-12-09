# -*- coding: utf-8 -*-
"""把本目录的分章节 Markdown 汇总成一个暗色科技风单页 HTML 阅读版。

用法： python build_kb.py
输出： 上一级目录 / LDLS高压脉冲电源零基础入门.html
内容源： [0-9][0-9]_*.md （按文件名排序）
"""
import os, re, glob, html, datetime

HERE = os.path.dirname(os.path.abspath(__file__))
PARENT = os.path.dirname(HERE)
OUT = os.path.join(PARENT, "LDLS高压脉冲电源零基础入门.html")
FILES = sorted(glob.glob(os.path.join(HERE, "[0-9][0-9]_*.md")))

ALLOWED_TAGS = ("sub", "/sub", "sup", "/sup", "br", "/br", "br/")


def inline(s):
    s = html.escape(s, quote=False)
    for t in ALLOWED_TAGS:
        s = s.replace("&lt;" + t + "&gt;", "<" + t + ">")
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    return s


def is_break(ls):
    return (not ls or ls.startswith("#") or ls.startswith("|") or ls.startswith(">")
            or ls.startswith("```") or ls.startswith("<svg") or ls.startswith("<details")
            or ls.startswith("<figure") or ls.startswith("<div")
            or ls.startswith("- ") or ls.startswith("* ")
            or re.match(r"^\d+\.\s", ls) or re.match(r"^---+$", ls))


def convert(lines, sec_id):
    out, toc2 = [], []
    i, n = 0, len(lines)
    while i < n:
        ls = lines[i].strip()
        if not ls:
            i += 1
            continue

        # 原样输出的内嵌 HTML（SVG 图等）
        if ls.startswith("<svg") or ls.startswith("<figure") or ls.startswith("<div"):
            out.append(ls)
            i += 1
            continue

        # details 折叠答案：保留标签，正文仍走 inline（粗体/代码）
        if ls.startswith("<details"):
            m = re.match(r"^(<details><summary>.*?</summary>)(.*)(</details>)$", ls)
            out.append((m.group(1) + inline(m.group(2)) + m.group(3)) if m else ls)
            i += 1
            continue

        # 代码块
        if ls.startswith("```"):
            i += 1
            buf = []
            while i < n and not lines[i].strip().startswith("```"):
                buf.append(lines[i].rstrip("\n"))
                i += 1
            i += 1
            out.append("<pre><code>" + html.escape("\n".join(buf)) + "</code></pre>")
            continue

        # 标题
        m = re.match(r"^(#{1,3})\s+(.*)$", ls)
        if m:
            lvl, txt = len(m.group(1)), m.group(2)
            if lvl == 1:
                out.append('<h1 id="%s">%s</h1>' % (sec_id, inline(txt)))
            elif lvl == 2:
                aid = "%s-h%d" % (sec_id, len(toc2) + 1)
                toc2.append((aid, re.sub(r"[*`]", "", txt)))
                out.append('<h2 id="%s">%s</h2>' % (aid, inline(txt)))
            else:
                out.append("<h3>%s</h3>" % inline(txt))
            i += 1
            continue

        if re.match(r"^---+$", ls):
            out.append("<hr>")
            i += 1
            continue

        # 表格
        if ls.startswith("|"):
            tbl = []
            while i < n and lines[i].strip().startswith("|"):
                tbl.append(lines[i].strip())
                i += 1
            rows = [[c.strip() for c in r.strip("|").split("|")] for r in tbl]
            rows = [r for r in rows if not all(re.fullmatch(r":?-{2,}:?", c or "") for c in r)]
            if rows:
                head, body = rows[0], rows[1:]
                t = '<div class="tw"><table><thead><tr>'
                t += "".join("<th>%s</th>" % inline(c) for c in head) + "</tr></thead><tbody>"
                for r in body:
                    t += "<tr>" + "".join("<td>%s</td>" % inline(c) for c in r) + "</tr>"
                t += "</tbody></table></div>"
                out.append(t)
            continue

        # 引用 / 提示框
        if ls.startswith(">"):
            buf = []
            while i < n and lines[i].strip().startswith(">"):
                buf.append(lines[i].strip().lstrip(">").strip())
                i += 1
            out.append('<div class="note">' + inline("<br>".join(buf)) + "</div>")
            continue

        # 列表（含 - [ ] 检查项）
        if ls.startswith("- ") or ls.startswith("* ") or re.match(r"^\d+\.\s", ls):
            items = []
            while i < n:
                cur = lines[i].strip()
                if cur.startswith("- ") or cur.startswith("* "):
                    items.append(cur[2:])
                    i += 1
                elif re.match(r"^\d+\.\s", cur):
                    items.append(re.sub(r"^\d+\.\s+", "", cur))
                    i += 1
                else:
                    break
            lis = []
            for it in items:
                if it.startswith("[ ] "):
                    lis.append('<li class="chk"><span class="box"></span>' + inline(it[4:]) + "</li>")
                elif it.startswith("[x] ") or it.startswith("[X] "):
                    lis.append('<li class="chk done"><span class="box">✓</span>' + inline(it[4:]) + "</li>")
                else:
                    lis.append("<li>" + inline(it) + "</li>")
            out.append("<ul>" + "".join(lis) + "</ul>")
            continue

        # 普通段落
        buf = []
        while i < n and not is_break(lines[i].strip()):
            buf.append(lines[i].strip())
            i += 1
        if buf:
            out.append("<p>" + inline("<br>".join(buf)) + "</p>")
    return "\n".join(out), toc2


def main():
    if not FILES:
        raise SystemExit("未找到 [0-9][0-9]_*.md 章节文件")
    chapters = []
    for idx, path in enumerate(FILES):
        with open(path, "r", encoding="utf-8") as f:
            lines = f.read().splitlines()
        title = "第 %d 章" % idx
        for l in lines:
            m = re.match(r"^#\s+(.*)$", l)
            if m:
                title = m.group(1).strip()
                break
        sid = "sec-%02d" % idx
        body, toc2 = convert(lines, sid)
        chapters.append({"sid": sid, "title": title, "body": body, "toc2": toc2,
                          "fname": os.path.basename(path)})

    # 导航
    nav = []
    for c in chapters:
        nav.append('<div class="navgroup"><a class="navtop" href="#%s">%s</a><div class="navsub">' % (
            c["sid"], html.escape(c["title"])))
        for aid, txt in c["toc2"]:
            nav.append('<a href="#%s">%s</a>' % (aid, html.escape(txt)))
        nav.append("</div></div>")
    nav_html = "\n".join(nav)

    # 正文 + 章间导航
    body_parts = []
    for i, c in enumerate(chapters):
        prev = chapters[i - 1] if i > 0 else None
        nxt = chapters[i + 1] if i + 1 < len(chapters) else None
        cn = ['<div class="chapnav">']
        if prev:
            cn.append('<a href="#%s">← 上一章：%s</a>' % (prev["sid"], html.escape(prev["title"])))
        else:
            cn.append("<span></span>")
        if nxt:
            cn.append('<a href="#%s">下一章：%s →</a>' % (nxt["sid"], html.escape(nxt["title"])))
        cn.append("</div>")
        body_parts.append('<section class="chap" id="%s">%s%s</section>' % (
            c["sid"], c["body"], "".join(cn)))

    stamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    doc = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>LDLS 高压脉冲电源 · 零基础入门知识库</title>
<style>
:root{--bg:#070d15;--bg2:#0a1220;--card:#0e1a2b;--line:#1c3550;--txt:#dbe8f5;
--dim:#8aa4bd;--cyan:#00e5ff;--green:#37f5a0;--amber:#ffb547;--pink:#ff4d6d}
*{box-sizing:border-box}
html{scroll-behavior:smooth}
body{margin:0;background:var(--bg);color:var(--txt);
font-family:"Microsoft YaHei","PingFang SC",Segoe UI,sans-serif;font-size:15px;line-height:1.85}
#bar{position:fixed;top:0;left:0;height:3px;width:0;background:linear-gradient(90deg,var(--cyan),var(--green));z-index:99;box-shadow:0 0 10px var(--cyan)}
.layout{display:flex;min-height:100vh}
.side{width:290px;flex:0 0 290px;background:var(--bg2);border-right:1px solid var(--line);
height:100vh;overflow-y:auto;position:sticky;top:0;padding:18px 14px 40px}
.side h1{font-size:16px;color:var(--cyan);margin:4px 0 4px;letter-spacing:.5px}
.side .sub{font-size:11px;color:var(--dim);margin-bottom:14px;line-height:1.6}
#q{width:100%;padding:9px 11px;background:#08131f;border:1px solid var(--line);border-radius:7px;
color:var(--txt);font-size:13px;outline:none;margin-bottom:6px}
#q:focus{border-color:var(--cyan);box-shadow:0 0 0 2px rgba(0,229,255,.12)}
.hint{font-size:11px;color:#5c7791;margin:0 0 14px}
.navgroup{margin-bottom:8px;border:1px solid #14283d;border-radius:8px;overflow:hidden}
.navgroup>a.navtop{display:block;padding:9px 11px;color:var(--txt);text-decoration:none;font-size:13px;
font-weight:600;background:#102033;border-left:3px solid var(--cyan)}
.navgroup>a.navtop:hover{background:#152c45}
.navsub{padding:4px 0 6px}
.navsub a{display:block;padding:4px 12px 4px 22px;color:var(--dim);text-decoration:none;font-size:12px;line-height:1.5}
.navsub a:hover{color:var(--cyan);background:#0d1c2d}
.navsub a.active{color:var(--green)}
main{flex:1;min-width:0;padding:0 0 80px}
.wrap{max-width:960px;margin:0 auto;padding:0 34px}
header.hero{padding:44px 0 26px;border-bottom:1px solid var(--line);margin-bottom:26px;
background:radial-gradient(900px 200px at 20% 0,rgba(0,229,255,.08),transparent)}
.hero .tag{display:inline-block;font-size:11px;color:var(--green);border:1px solid #1e5f4a;
border-radius:20px;padding:2px 11px;margin-bottom:14px;letter-spacing:1px}
.hero h1{font-size:30px;margin:0 0 10px;color:#eaf4ff;letter-spacing:.5px}
.hero h1 span{color:var(--cyan)}
.hero p{color:var(--dim);margin:4px 0;font-size:13px}
.chap{padding:8px 0 18px;scroll-margin-top:14px}
h1{font-size:25px;color:#eaf4ff;border-left:4px solid var(--cyan);padding-left:14px;margin:34px 0 20px;
line-height:1.45}
h2{font-size:19px;color:var(--cyan);margin:30px 0 14px;padding-bottom:7px;border-bottom:1px solid var(--line);scroll-margin-top:14px}
h3{font-size:16px;color:var(--amber);margin:22px 0 10px}
p{margin:11px 0}
strong{color:#fff;font-weight:600}
code{background:#12233a;color:#7fe3ff;padding:1px 5px;border-radius:4px;
font-family:Consolas,"Courier New",monospace;font-size:.9em}
pre{background:#08131f;border:1px solid var(--line);border-left:3px solid var(--cyan);border-radius:8px;
padding:14px 16px;overflow-x:auto;margin:14px 0}
pre code{background:none;color:#cfe6ff;padding:0;font-size:13px;line-height:1.65}
hr{border:0;border-top:1px solid var(--line);margin:26px 0}
ul{padding-left:22px;margin:11px 0}
li{margin:5px 0}
li.chk{list-style:none;margin-left:-18px;display:flex;gap:9px;align-items:flex-start}
.box{display:inline-block;width:14px;height:14px;flex:0 0 14px;border:1px solid #3a5570;border-radius:3px;margin-top:5px}
li.done .box{border-color:var(--green);color:var(--green);font-size:11px;line-height:12px;text-align:center}
.note{background:linear-gradient(90deg,rgba(0,229,255,.07),rgba(0,229,255,.01));
border-left:3px solid var(--cyan);border-radius:0 8px 8px 0;padding:11px 15px;margin:14px 0;color:#bcd4e8;font-size:14px}
.tw{overflow-x:auto;margin:14px 0;border:1px solid var(--line);border-radius:8px}
table{border-collapse:collapse;width:100%;font-size:13.5px}
th{background:#12263c;color:var(--cyan);text-align:left;padding:9px 12px;border-bottom:1px solid var(--line);white-space:nowrap}
td{padding:8px 12px;border-bottom:1px solid #14283d;vertical-align:top}
tr:nth-child(even) td{background:rgba(255,255,255,.015)}
tr:hover td{background:rgba(0,229,255,.05)}
td code{white-space:nowrap}
svg{display:block;margin:16px 0;border:1px solid var(--line);border-radius:8px;max-width:100%;height:auto}
details{background:#0d1c2d;border:1px solid var(--line);border-radius:8px;padding:9px 14px;margin:9px 0 14px}
summary{cursor:pointer;color:var(--green);font-size:13px;font-weight:600}
details code{white-space:normal}
.chapnav{display:flex;justify-content:space-between;gap:12px;margin:34px 0 6px;padding-top:14px;border-top:1px solid var(--line)}
.chapnav a{color:var(--dim);text-decoration:none;font-size:13px;border:1px solid var(--line);
padding:8px 14px;border-radius:7px;max-width:46%}
.chapnav a:hover{color:var(--cyan);border-color:var(--cyan)}
footer{color:#5c7791;font-size:12px;text-align:center;padding:24px;border-top:1px solid var(--line)}
@media(max-width:900px){.side{position:relative;width:100%;height:auto;flex:none;border-right:0;border-bottom:1px solid var(--line)}
.layout{display:block}.wrap{padding:0 18px}.hero h1{font-size:23px}h1{font-size:21px}}
</style>
</head>
<body>
<div id="bar"></div>
<div class="layout">
<aside class="side">
  <h1>LDLS 高压脉冲电源</h1>
  <div class="sub">零基础入门知识库 · −20 kV / 10 pF / 100 ns / 3 µs ±5% / 100 Hz<br>共 __N__ 篇 · 生成于 __STAMP__</div>
  <input id="q" placeholder="搜索章节 / 小节…" autocomplete="off">
  <div class="hint">输入关键词过滤目录；点击章节可跳转</div>
  <nav id="nav">__NAV__</nav>
</aside>
<main><div class="wrap">
<header class="hero">
  <div class="tag">AIMaker-Lab · 工程知识库</div>
  <h1>LDLS 高压脉冲电源 <span>从零上手</span></h1>
  <p>从基本原理 → 波形语言 → 指标推导 → 电路拓扑 → 测量安全 → 工作路线</p>
  <p>指标基线：负高压 −20 kV ｜ 负载 10 pF ｜ 前沿 ≤100 ns ｜ FWHM 3 µs ±5% ｜ PRR 100 Hz</p>
</header>
__BODY__
<footer>Markdown 源文件位于 LDLS高压脉冲电源知识库/ 目录 · 本页由 build_kb.py 自动生成，内容与源文件一致</footer>
</div></main>
</div>
<script>
// 目录搜索
var q=document.getElementById('q');
q.addEventListener('input',function(){
  var k=this.value.trim().toLowerCase();
  document.querySelectorAll('#nav a').forEach(function(a){
    var g=a.closest('.navgroup');
    a.style.display=(!k||a.textContent.toLowerCase().indexOf(k)>=0)?'':'none';
  });
  document.querySelectorAll('#nav .navgroup').forEach(function(g){
    if(k){ g.querySelector('.navtop').style.display=''; g.style.display=''; }
  });
  if(!k) return;
});
// 滚动进度 + 当前小节高亮
var bar=document.getElementById('bar');
var links=[].slice.call(document.querySelectorAll('#nav a'));
window.addEventListener('scroll',function(){
  var h=document.documentElement;
  var p=h.scrollTop/(h.scrollHeight-h.clientHeight)*100;
  bar.style.width=p+'%';
  var cur=null;
  links.forEach(function(a){
    var el=document.querySelector(a.getAttribute('href'));
    if(el && el.getBoundingClientRect().top<140) cur=a;
  });
  links.forEach(function(a){a.classList.remove('active')});
  if(cur) cur.classList.add('active');
},{passive:true});
</script>
</body></html>"""

    doc = (doc.replace("__NAV__", nav_html)
              .replace("__BODY__", "\n".join(body_parts))
              .replace("__N__", str(len(chapters)))
              .replace("__STAMP__", stamp))
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(doc)
    print("OK: %s" % OUT)
    print("章节数: %d ｜ 二级目录项: %d ｜ 字节: %d" % (
        len(chapters), sum(len(c["toc2"]) for c in chapters), len(doc.encode("utf-8"))))
    for c in chapters:
        print("  %s  %-38s %2d 小节" % (c["sid"], c["fname"], len(c["toc2"])))


if __name__ == "__main__":
    main()
