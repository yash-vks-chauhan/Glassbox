"""Render the GlassBox identity board (brand/glassbox-identity.png) from the files in brand/.

usage: python board.py            (needs Node with Playwright; see brand/README.md)
"""

import base64
import os
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
BRAND = os.path.dirname(HERE)
SHOT = os.path.join(HERE, "shot_full.js")


def uri(rel):
    path = os.path.join(BRAND, rel)
    mime = "image/svg+xml" if path.endswith(".svg") else "image/png"
    with open(path, "rb") as f:
        return f"data:{mime};base64,{base64.b64encode(f.read()).decode()}"


PALETTE = [("White", "#FFFFFF"), ("Paper", "#F5F5F4"), ("Mist", "#E7E7E5"), ("Frost", "#D4D5D6"),
           ("Steel", "#8A8C90"), ("Smoke", "#4E4F53"), ("Graphite", "#3A3B3E"), ("Charcoal", "#1C1D1F")]


def mark_section(key, title, line, light3d, dark3d):
    m = f"mark/{key}"
    ladder = lambda sfx: "".join(  # noqa: E731
        f'<div class="ms"><img src="{uri(f"{m}/glassbox-mark{sfx if s > 32 else "-sm" + sfx}.svg")}" width="{s}" height="{s}"><span>{s}</span></div>'
        for s in (64, 48, 32, 24, 16))
    return f"""
<section class="mk">
  <div class="head"><h2>{title}</h2><p>{line}</p></div>
  <div class="grid">
    <div class="card paper r3d"><span class="tag">3D</span><img src="{uri(light3d)}"></div>
    <div class="card dark r3d"><span class="tag">3D, on charcoal</span><img src="{uri(dark3d)}"></div>
    <div class="card white flat"><span class="tag">Mark</span><img src="{uri(f"{m}/glassbox-mark.svg")}"></div>
    <div class="card dark flat"><span class="tag">Reversed</span><img src="{uri(f"{m}/glassbox-mark-dark.svg")}"></div>
    <div class="card paper apps"><span class="tag">App icon</span><img src="{uri(f"{m}/app/app-icon.png")}"><img src="{uri(f"{m}/app/app-icon-light.png")}"></div>
    <div class="card white lad"><span class="tag">Small sizes</span><div class="l">{ladder("")}</div><div class="l dk">{ladder("-dark")}</div></div>
  </div>
</section>"""


def build(out=os.path.join(BRAND, "glassbox-identity.png")):
    sw = "".join(f'<div class="sw"><div class="chip" style="background:{h}"></div><b>{n}</b><code>{h}</code></div>' for n, h in PALETTE)
    html = f"""<!doctype html><html><head><meta charset="utf-8"><style>
* {{ box-sizing: border-box; }}
body {{ margin: 0; width: 1600px; background: #ECECEA; font: 14px/1.45 -apple-system, "Segoe UI", Inter, sans-serif; color: #1C1D1F; }}
.wrap {{ padding: 56px; display: grid; gap: 22px; }}
h1 {{ font-size: 13px; letter-spacing: .16em; text-transform: uppercase; margin: 0 0 4px 4px; font-weight: 600; }}
.card {{ border-radius: 18px; position: relative; display: flex; align-items: center; justify-content: center; overflow: hidden; }}
.card .tag {{ position: absolute; left: 20px; top: 16px; font-size: 11px; letter-spacing: .14em; text-transform: uppercase; color: #8A8C90; }}
.white {{ background: #fff; }} .paper {{ background: #F5F5F4; }} .dark {{ background: #1C1D1F; }} .dark .tag {{ color: #6E7074; }}
.logo {{ display: grid; grid-template-columns: 1fr 1fr; gap: 18px; }} .logo .card {{ height: 220px; }} .logo img {{ height: 84px; }}
.mk .head {{ display: flex; align-items: baseline; gap: 18px; margin: 10px 4px 12px; }}
.mk h2 {{ margin: 0; font-size: 24px; letter-spacing: -0.01em; }} .mk p {{ margin: 0; color: #55575B; }}
.grid {{ display: grid; grid-template-columns: repeat(6, 1fr); grid-auto-rows: 250px; gap: 18px; }}
.r3d {{ grid-column: span 3; grid-row: span 2; }} .r3d img {{ width: 92%; height: 92%; object-fit: contain; }}
.flat img {{ width: 150px; height: 150px; }} .flat {{ grid-column: span 1; }}
.apps {{ grid-column: span 2; gap: 22px; }} .apps img {{ width: 150px; height: 150px; }}
.lad {{ grid-column: span 2; flex-direction: column; padding: 0; }}
.lad .l {{ flex: 1; width: 100%; display: flex; align-items: center; justify-content: center; gap: 24px; }} .lad .dk {{ background: #1C1D1F; }}
.ms {{ display: flex; flex-direction: column; align-items: center; gap: 8px; }} .ms span {{ font-size: 10px; color: #8A8C90; }}
.l3d {{ display: grid; grid-template-columns: 1fr 1fr; gap: 18px; }} .l3d .card {{ height: 230px; }} .l3d img {{ width: 96%; }}
.foot {{ display: grid; grid-template-columns: 1.7fr 1fr; gap: 18px; }} .foot .card {{ height: 200px; }}
.sws {{ display: flex; gap: 12px; }} .sw {{ width: 92px; display: flex; flex-direction: column; gap: 5px; font-size: 12px; }}
.chip {{ height: 64px; border-radius: 10px; box-shadow: inset 0 0 0 1px rgba(0,0,0,.06); }} .sw code {{ color: #6B6D72; font-size: 11px; }}
.type {{ flex-direction: column; gap: 10px; }} .type img {{ height: 54px; }} .type p {{ margin: 0; color: #55575B; }}
</style></head><body><div class="wrap">
<h1>GlassBox · identity</h1>
<div class="logo">
  <div class="card white"><span class="tag">Logotype</span><img src="{uri("logotype/glassbox-logotype-charcoal.svg")}"></div>
  <div class="card dark"><span class="tag">Logotype, reversed</span><img src="{uri("logotype/glassbox-logotype-white.svg")}"></div>
</div>
{mark_section("three-panes", "Three Panes", "Primary mark. Three panes of glass: where two overlap the box's edges appear, where all three overlap the core appears. An answer exists only where the sources agree.", "mark/three-panes/3d/three-panes-3d-paper-1024.png", "mark/three-panes/3d/three-panes-3d-dark-1024.png")}
{mark_section("glass-corner", "The Glass Corner", "Alternate mark. A solid box whose corner facing you is clear glass; the edges run on through it. Nothing is cut away: you can see in.", "mark/glass-corner/3d/glass-corner-3d-floating-rgba.png", "mark/glass-corner/3d/glass-corner-3d-floating-dark-rgba.png")}
<div class="l3d">
  <div class="card paper"><span class="tag">3D logotype</span><img src="{uri("logotype-3d/glassbox-logotype-3d-paper.png")}"></div>
  <div class="card dark"><span class="tag">3D logotype, glass and solid</span><img src="{uri("logotype-3d/glassbox-logotype-3d-glass-and-solid-dark.png")}"></div>
</div>
<div class="foot">
  <div class="card white"><span class="tag">Palette</span><div class="sws">{sw}</div></div>
  <div class="card white type"><span class="tag">Type</span><img src="{uri("wordmark/glassbox-wordmark-charcoal.svg")}"><p>Instrument Sans SemiBold, tracking −1.5%</p></div>
</div>
</div></body></html>"""
    page = os.path.join(HERE, ".board.html")
    with open(page, "w") as f:
        f.write(html)
    npm_root = subprocess.run(["npm", "root", "-g"], capture_output=True, text=True).stdout.strip()
    subprocess.run(["node", SHOT, page, out], check=True, env={**os.environ, "NODE_PATH": npm_root})
    os.remove(page)
    print("wrote", out)


if __name__ == "__main__":
    build()
