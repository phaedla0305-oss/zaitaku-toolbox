"""挿絵を描くための小さな部品（2026-12-28、4サイトの刷新）。外部の画像・素材は使わず、すべてコードで描く。"""
from __future__ import annotations

import math
import random


def n(v: float) -> str:
    return f"{v:.1f}".rstrip("0").rstrip(".")


def attrs(kw: dict) -> str:
    return "".join(f' {k.rstrip("_").replace("_", "-")}="{n(v) if isinstance(v, float) else v}"' for k, v in kw.items())


def rect(x, y, w, h, fill="none", rx=0, **kw) -> str:
    return f'<rect x="{n(x)}" y="{n(y)}" width="{n(w)}" height="{n(h)}"{f" rx={chr(34)}{n(rx)}{chr(34)}" if rx else ""} fill="{fill}"{attrs(kw)}/>'


def circ(x, y, r, fill="none", **kw) -> str:
    return f'<circle cx="{n(x)}" cy="{n(y)}" r="{n(r)}" fill="{fill}"{attrs(kw)}/>'


def oval(x, y, rx, ry, fill="none", **kw) -> str:
    return f'<ellipse cx="{n(x)}" cy="{n(y)}" rx="{n(rx)}" ry="{n(ry)}" fill="{fill}"{attrs(kw)}/>'


def path(d: str, fill="none", **kw) -> str:
    return f'<path d="{d}" fill="{fill}"{attrs(kw)}/>'


def line(d: str, stroke: str, w: float = 2, **kw) -> str:
    return f'<path d="{d}" fill="none" stroke="{stroke}" stroke-width="{n(w)}" stroke-linecap="round" stroke-linejoin="round"{attrs(kw)}/>'


def poly(pts, fill="none", **kw) -> str:
    return f'<path d="M{" L".join(f"{n(x)} {n(y)}" for x, y in pts)}Z" fill="{fill}"{attrs(kw)}/>'


def g(body: str, **kw) -> str:
    return f"<g{attrs(kw)}>{body}</g>"


def grad(id_: str, stops, x1=0, y1=0, x2=0, y2=1) -> str:
    s = "".join(f'<stop offset="{o}" stop-color="{c}"' + (f' stop-opacity="{a[0]}"' if a else "") + "/>" for o, c, *a in stops)
    return f'<linearGradient id="{id_}" x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}">{s}</linearGradient>'


def radial(id_: str, stops) -> str:
    s = "".join(f'<stop offset="{o}" stop-color="{c}"' + (f' stop-opacity="{a[0]}"' if a else "") + "/>" for o, c, *a in stops)
    return f'<radialGradient id="{id_}">{s}</radialGradient>'


def blob(cx, cy, rx, ry, rnd: random.Random, k=9, j=.16) -> str:
    """葉のかたまりのような、ふちの揺れた丸"""
    pts = []
    for i in range(k):
        a = 2 * math.pi * i / k
        f = 1 + rnd.uniform(-j, j)
        pts.append((cx + math.cos(a) * rx * f, cy + math.sin(a) * ry * f))
    def n(v):  # 小数を持たせない（枚数が多く、ファイルの大きさに効く）
        return str(round(v))
    d = ""
    for i in range(k):
        (x0, y0), (x1, y1) = pts[i], pts[(i + 1) % k]
        mx, my = (x0 + x1) / 2, (y0 + y1) / 2
        d += f"M{n(mx)} {n(my)}" if not i else ""
        x2, y2 = pts[(i + 2) % k]
        d += f"Q{n(x1)} {n(y1)} {n((x1 + x2) / 2)} {n((y1 + y2) / 2)}"
    return d + "Z"


def svg(body: str, box: str, defs: str = "", label: str = "") -> str:
    x, y, w, h = box.split()
    a11y = f'role="img" aria-label="{label}"' if label else 'aria-hidden="true"'
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{box}" width="{w}" height="{h}" preserveAspectRatio="xMidYMid slice" {a11y}>{f"<defs>{defs}</defs>" if defs else ""}{body}</svg>'
