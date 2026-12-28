"""ひとり総務のITの挿絵：小さな会社のIT地図（等角図、1200x660）。それぞれの場所が、記事への入口になる。"""
from __future__ import annotations

from .draw import circ, g, grad, line, n, oval, path, poly, rect, svg

NAVY, INK, TEAL, MINT, PALE, WHITE = "#12305A", "#0B1F3D", "#0B8C86", "#BFE5E1", "#E8F0F6", "#FFFFFF"
L, R, T = "#C9D8E6", "#A9BED3", "#F4F8FB"  # 左面・右面・上面
U, OX, OY = 44, 600, 134


def P(x, y, z=0):
    return OX + (x - y) * .866 * U, OY + (x + y) * .5 * U - z * U


def face(pts, fill, **kw) -> str:
    return poly([P(*p) for p in pts], fill, **kw)


def box(x, y, z, w, d, h, top=T, left=L, right=R, edge=NAVY, sw=1.4) -> str:
    kw = {"stroke": edge, "stroke_width": sw, "stroke_linejoin": "round"}
    return (face([(x, y + d, z), (x + w, y + d, z), (x + w, y + d, z + h), (x, y + d, z + h)], left, **kw)
            + face([(x + w, y, z), (x + w, y + d, z), (x + w, y + d, z + h), (x + w, y, z + h)], right, **kw)
            + face([(x, y, z + h), (x + w, y, z + h), (x + w, y + d, z + h), (x, y + d, z + h)], top, **kw))


def on_left(x, y, z, w, h, fill, **kw) -> str:   # y=一定の面（左手前を向く面）に貼る
    return face([(x, y, z), (x + w, y, z), (x + w, y, z + h), (x, y, z + h)], fill, **kw)


def on_right(x, y, z, d, h, fill, **kw) -> str:  # x=一定の面（右手前を向く面）に貼る
    return face([(x, y, z), (x, y + d, z), (x, y + d, z + h), (x, y, z + h)], fill, **kw)


def wire(pts, c=TEAL, w=3, **kw) -> str:
    return line("M" + "L".join(f"{n(a)} {n(b)}" for a, b in (P(*p) for p in pts)), c, w, **kw)


def _defs() -> str:
    return grad("mf", [(0, "#F7FAFC"), (1, "#E3ECF4")], 0, 0, 1, 1) + grad("ms", [(0, "#17407A"), (1, "#0B1F3D")], 0, 0, 1, 1) + grad("mt", [(0, "#13A39C"), (1, "#0A726D")]) + grad("mg", [(0, "#D7F0ED"), (1, "#9FD6D0")], 0, 0, 1, 1)


def _floor() -> str:
    o = path("M600 650L150 424 600 198 1050 424Z", "#DCE6EF", opacity=".55") + box(0, 0, -.3, 10, 8, .3, "url(#mf)", "#B7C8D9", "#93AAC2", sw=1.8)
    o += "".join(wire([(k, 0), (k, 8)], "#D3DFEA", 1) for k in range(1, 10)) + "".join(wire([(0, k), (10, k)], "#D3DFEA", 1) for k in range(1, 8))
    # 奥の壁：窓・ホワイトボード・時計
    o += face([(0, 0, 0), (10, 0, 0), (10, 0, 2.7), (0, 0, 2.7)], "#EEF4F9", stroke=NAVY, stroke_width=1.6) + face([(0, 0, 0), (0, 8, 0), (0, 8, 2.7), (0, 0, 2.7)], "#DDE8F1", stroke=NAVY, stroke_width=1.6)
    o += face([(0, 0, 2.7), (10, 0, 2.7), (10, -.16, 2.7), (-.16, -.16, 2.7), (-.16, 8, 2.7), (0, 8, 2.7)], WHITE, stroke=NAVY, stroke_width=1.4)
    o += on_left(0, 0, 0, 10, .16, "#C9D8E6") + on_right(0, 0, 0, 8, .16, "#B7C8D9")
    for x in (.7, 2.5):  # 窓
        o += on_left(x, 0, 1, 1.5, 1.25, "url(#mg)", stroke=NAVY, stroke_width=1.8) + wire([(x + .75, 0, 1), (x + .75, 0, 2.25)], NAVY, 1.6) + wire([(x + .15, 0, 1.2), (x + .5, 0, 2.05)], WHITE, 3) + "".join(wire([(x, 0, 2.25 - k * .09), (x + 1.5, 0, 2.25 - k * .09)], "#8FA9C2", 1.3) for k in range(1, 5))
    # 台帳のボード（アカウント・期限の表）
    o += on_right(0, 4.4, .95, 2.9, 1.4, WHITE, stroke=NAVY, stroke_width=2) + on_right(0, 4.4, 2.1, 2.9, .25, NAVY)
    for r in range(4):
        z = 1.83 - r * .24
        o += on_right(0, 6.7, z, .4, .12, "#8FA9C2") + on_right(0, 5.5, z, .95, .1, "#C9D8E6") + on_right(0, 4.7, z, .5, .13, TEAL if r != 2 else "#E2574C")
    o += on_right(0, .9, .9, 1.9, 1.35, "#F4F8FB", stroke=NAVY, stroke_width=1.6) + "".join(on_right(0, 1.05 + c * .58, 1.62 - r * .55, .48, .46, c0, stroke=NAVY, stroke_width=.8) for r in range(2) for c, c0 in enumerate((MINT, "#FFE9A8", WHITE)))
    return o


def _pc(x, y, on=1) -> str:
    """机とPC・椅子"""
    o = "".join(box(a, b, 0, .1, .1, .82, R, L, R, sw=.9) for a, b in ((x, y), (x + 1.75, y), (x, y + .95), (x + 1.75, y + .95)))
    o += box(x - .05, y - .05, .82, 2, 1.15, .09, WHITE, "#D5E1EC", "#B7C8D9")
    o += box(x + .1, y + .1, .05, .5, .8, .72, WHITE, "#D5E1EC", "#B7C8D9", sw=1) + "".join(on_left(x + .16, y + .9, .12 + k * .22, .38, .17, "#EEF4F9", stroke="#8FA9C2", stroke_width=.8) for k in range(3))
    # 画面
    o += box(x + .75, y + .3, .91, .4, .22, .03, "#8FA9C2", "#8FA9C2", "#6F8CAA", sw=.8) + box(x + .92, y + .37, .94, .07, .05, .2, "#8FA9C2", "#8FA9C2", "#6F8CAA", sw=.7)
    o += box(x + .3, y + .36, 1.1, 1.3, .07, .82, NAVY, NAVY, INK, sw=1.2) + on_left(x + .35, y + .43, 1.15, 1.2, .72, "url(#ms)")
    if on == 1:  # 管理画面
        o += on_left(x + .35, y + .43, 1.15, .3, .72, "#1D4E8F") + "".join(on_left(x + .4, y + .43, 1.72 - k * .13, .18, .05, "#8FB4DD") for k in range(4)) + "".join(on_left(x + .72, y + .43, 1.7 - k * .16, .4, .07, WHITE) + on_left(x + 1.27, y + .43, 1.69 - k * .16, .18, .09, "#35C2A9" if k != 1 else "#E2574C") for k in range(4))
    elif on == 2:  # 更新中
        o += on_left(x + .72, y + .43, 1.5, .46, .06, WHITE) + on_left(x + .55, y + .43, 1.32, .8, .08, "#3A6399") + on_left(x + .55, y + .43, 1.32, .5, .08, "#35C2A9")
    else:  # メール
        o += "".join(on_left(x + .42, y + .43, 1.72 - k * .13, 1.04, .09, "#2C5F9F" if k != 0 else "#35C2A9") + on_left(x + .46, y + .43, 1.74 - k * .13, .09, .05, WHITE) for k in range(5))
    o += box(x + .5, y + .72, .91, .85, .24, .03, WHITE, "#C9D8E6", "#A9BED3", sw=.8) + "".join(wire([(x + .55, y + .76 + k * .06, .945), (x + 1.3, y + .76 + k * .06, .945)], "#8FA9C2", 1) for k in range(3)) + box(x + 1.45, y + .76, .91, .11, .17, .04, WHITE, "#C9D8E6", "#A9BED3", sw=.7)
    # 椅子
    a, b = x + .72, y + 1.35
    o += wire([(a + .3, b + .3, .42), (a + .3, b + .3, .08)], NAVY, 3.6) + wire([(a, b + .3, .05), (a + .6, b + .3, .05)], NAVY, 3) + wire([(a + .3, b, .05), (a + .3, b + .6, .05)], NAVY, 3) + box(a, b, .42, .62, .6, .1, "#19B3AA", TEAL, "#0A726D", sw=1) + box(a + .03, b + .56, .6, .56, .08, .62, "#19B3AA", TEAL, "#0A726D", sw=1)
    return o


def _rack() -> str:
    x, y = 7.6, .35
    o = box(x, y, 0, 1.35, 1.1, 2.35, "#2A4D7E", "#1A3B69", INK, sw=1.6) + on_left(x + .1, y + 1.1, .1, 1.15, 2.14, "#0F2A50")
    for k in range(7):
        z = 1.92 - k * .29
        o += on_left(x + .15, y + 1.1, z, 1.05, .23, "#E8F0F6" if k % 3 else "#C9D8E6", stroke=INK, stroke_width=.8) + "".join(on_left(x + .22 + c * .1, y + 1.1, z + .06, .05, .11, "#6F8CAA") for c in range(5)) + "".join(circ(*P(x + .92 + c * .1, y + 1.1, z + .12), 1.9, ("#19B3AA", "#35C2A9", "#F2B544")[(k + c) % 3]) for c in range(3))
    return o + "".join(on_right(x + 1.35, y + .2, .3 + k * .22, .7, .07, "#1A3B69") for k in range(8))


def _router() -> str:
    # 棚と、会社のルーター・ハブ
    o = box(5, .1, 0, 1.7, .75, 1, WHITE, "#D5E1EC", "#B7C8D9") + "".join(on_left(5.07 + c * .82, .85, .08, .74, .84, "#EEF4F9", stroke="#8FA9C2", stroke_width=1) + circ(*P(5.7 + c * .3, .85, .5), 2.4, NAVY) for c in range(2))
    o += box(5.15, .22, 1, .95, .5, .2, "#1D4E8F", NAVY, INK) + "".join(on_left(5.22 + k * .14, .72, 1.06, .09, .08, "#8FB4DD") for k in range(4)) + "".join(circ(*P(5.86 + k * .09, .72, 1.1), 1.7, c) for k, c in enumerate(("#35C2A9", "#35C2A9", "#F2B544")))
    for a in (5.22, 6):
        o += wire([(a, .28, 1.2), (a, .28, 1.85)], INK, 4.4) + wire([(a, .28, 1.2), (a, .28, 1.85)], "#3A6399", 2)
    o += box(6.2, .25, 1, .4, .42, .3, WHITE, "#D5E1EC", "#B7C8D9") + "".join(circ(*P(6.28 + k * .1, .67, 1.16), 1.5, "#35C2A9") for k in range(3))
    X, Y = P(5.62, .28, 2.05)
    return o + "".join(line(f"M{n(X - r)} {n(Y - r * .3)}A{r * 1.2:.0f} {r * 1.2:.0f} 0 0 1 {n(X + r)} {n(Y - r * .3)}", TEAL, 4, opacity=f"{1 - k * .25:.2f}") for k, r in enumerate((9, 18, 27)))


def _misc() -> str:
    # 書類棚・複合機・観葉植物・金庫（台帳とパスワード）
    o = box(.25, .3, 0, 1.5, .7, 1.5, WHITE, "#D5E1EC", "#B7C8D9") + "".join(on_left(.32, 1, .08 + r * .47, 1.36, .4, "#DDE8F1", stroke="#8FA9C2", stroke_width=1) + "".join(on_left(.38 + k * .155, 1, .1 + r * .47, .12, .33, c) for k, c in enumerate(("#1D4E8F", "#1D4E8F", MINT, TEAL, "#8FB4DD", "#1D4E8F", "#F2B544", TEAL))) for r in range(3))
    o += box(.4, .4, 1.5, .55, .45, .28, "#EAD9B8", "#D9C195", "#C2A772", sw=1)
    p = box(8.5, 5.2, 0, 1.15, 1.2, .95, "#F4F8FB", "#D5E1EC", "#B7C8D9") + on_left(8.6, 6.4, .12, .95, .24, WHITE, stroke="#8FA9C2", stroke_width=1) + on_left(8.6, 6.4, .42, .95, .24, WHITE, stroke="#8FA9C2", stroke_width=1) + box(8.5, 5.2, .95, 1.15, 1.2, .28, "#3A6399", "#1D4E8F", NAVY) + box(8.6, 5.3, 1.23, .95, .75, .08, WHITE, "#C9D8E6", "#A9BED3", sw=1) + on_left(8.75, 6.4, 1.02, .4, .13, "#35C2A9") + box(8.75, 6.25, .92, .6, .42, .03, WHITE, WHITE, "#D5E1EC", sw=.8)
    pl = box(9.1, 7.1, 0, .5, .5, .42, "#6B4A30", WHITE, "#C9D8E6")
    X, Y = P(9.35, 7.35, .45)
    for a, h in ((-58, 40), (-30, 56), (-4, 64), (24, 54), (52, 42)):
        pl += g(path(f"M0 0C-11 {-h * .4:.0f} -8 {-h * .8:.0f} 0 {-h}C8 {-h * .8:.0f} 11 {-h * .4:.0f} 0 0Z", "#19967A" if a % 4 else "#0F7560", stroke=NAVY, stroke_width=1) + line(f"M0 -4V{-h + 8}", "#8FE0C8", 1.2), transform=f"translate({n(X)} {n(Y)}) rotate({a})")
    return o + p + pl


def _outside() -> str:
    """会社の外：ドメイン（看板）・メール・ホームページ（ブラウザ）・クラウド"""
    o = ""
    # ドメインの看板（左奥）
    x, y = 116, 70
    o += oval(x + 74, y + 214, 74, 14, "#C9D8E6") + rect(x + 68, y + 86, 12, 128, "#3A6399") + rect(x + 68, y + 86, 4, 128, "#8FB4DD") + rect(x + 46, y + 208, 56, 9, NAVY, 3) + rect(x + 6, y + 6, 148, 84, "#0A726D", 9) + rect(x, y, 148, 84, "url(#mt)", 9) + rect(x + 6, y + 6, 136, 72, stroke="#8FE0D8", stroke_width=1.6, rx=6)
    o += circ(x + 32, y + 42, 17, stroke=WHITE, stroke_width=3) + line(f"M{x + 15} {y + 42}h34M{x + 32} {y + 25}c-11 11-11 23 0 34c11-11 11-23 0-34", WHITE, 2.4) + f'<text x="{x + 58}" y="{y + 40}" font-family="Segoe UI,Arial,sans-serif" font-size="19" font-weight="700" fill="#fff">example</text><text x="{x + 58}" y="{y + 61}" font-family="Segoe UI,Arial,sans-serif" font-size="16" font-weight="700" fill="#BFF3EC">.co.jp</text>'
    # ホームページのブラウザ（右奥）
    x, y = 930, 60
    o += rect(x + 8, y + 9, 196, 132, "#A9BED3", 9) + rect(x, y, 196, 132, WHITE, 9, stroke=NAVY, stroke_width=2.4) + path(f"M{x} {y + 26}V{y + 9}a9 9 0 0 1 9-9h178a9 9 0 0 1 9 9v17z", NAVY) + "".join(circ(x + 14 + k * 12, y + 13, 3.4, c) for k, c in enumerate(("#E2574C", "#F2B544", "#35C2A9"))) + rect(x + 54, y + 7, 128, 12, "#3A6399", 6) + line(f"M{x + 62} {y + 13}v-2a3 3 0 0 1 6 0v2", WHITE, 1.6) + rect(x + 60.5, y + 12.5, 9, 5, "#7FE0D2", 1) + line(f"M{x + 76} {y + 13}h52", "#BFD3EA", 2.4)
    o += rect(x + 12, y + 36, 172, 38, MINT, 3) + path(f"M{x + 12} {y + 74}l40-24 26 14 34-22 72 32z", "#19B3AA") + circ(x + 150, y + 49, 6, WHITE) + "".join(rect(x + 12 + k * 60, y + 82, 52, 24, "#E8F0F6", 3) + line(f"M{x + 12 + k * 60} {y + 114}h42M{x + 12 + k * 60} {y + 121}h30", "#A9BED3", 3) for k in range(3))
    # クラウドのメール（左手前）と封筒
    def env(x, y, s, c=WHITE):
        return g(rect(3, 4, 62, 42, "#A9BED3", 4) + rect(0, 0, 62, 42, c, 4, stroke=NAVY, stroke_width=2.2) + line("M2 4L31 25 60 4M2 39L23 20M60 39L39 20", NAVY, 2.2), transform=f"translate({x} {y}) scale({s})")
    o += line("M300 372C214 400 140 460 122 520", TEAL, 3, stroke_dasharray="2 9") + env(60, 520, 1.35) + env(196, 398, .8, MINT) + env(54, 430, .62)
    o += circ(146, 522, 13, "#E2574C") + line("M146 515v8M146 528v.4", WHITE, 3)
    # クラウド（右手前）：鍵のかかった雲
    x, y = 1010, 520
    o += path(f"M{x + 8} {y + 74}c-34 0-40-46-6-52c0-34 44-44 60-18c26-14 56 6 50 32c30 4 28 40-4 40z", "#A9BED3") + path(f"M{x} {y + 66}c-34 0-40-46-6-52c0-34 44-44 60-18c26-14 56 6 50 32c30 4 28 38-4 38z", WHITE, stroke=NAVY, stroke_width=2.4) + line(f"M{x + 34} {y + 32}v-8a11 11 0 0 1 22 0v8", NAVY, 4) + rect(x + 28, y + 31, 34, 25, TEAL, 4) + circ(x + 45, y + 41, 3.4, WHITE) + rect(x + 43.4, y + 41, 3.2, 8, WHITE)
    return o


def _wires() -> str:
    o = wire([(5.6, .9, 0), (5.6, 1.7, 0), (8.3, 1.7, 0), (8.3, 1.45, 0)], TEAL, 3.4) + wire([(5.6, 1.7, 0), (5.6, 7.3, 0), (1.4, 7.3, 0)], TEAL, 3.4) + wire([(5.6, 4.4, 0), (3.4, 4.4, 0)], TEAL, 3.4) + wire([(5.6, 3.9, 0), (8, 3.9, 0), (8, 5.8, 0), (8.5, 5.8, 0)], TEAL, 3.4)
    return o + "".join(circ(*P(a, b), 4.6, WHITE, stroke=TEAL, stroke_width=2.6) for a, b in ((5.6, 1.7), (5.6, 3.9), (5.6, 4.4), (8, 3.9), (5.6, 7.3)))


def _links() -> str:
    (a, b), (c, d), (e, f) = P(0, 0, 2.7), P(8.3, .9, 2.35), P(10, 6.6, .2)
    o = line(f"M264 118C360 60 470 60 {n(a)} {n(b)}", TEAL, 3, stroke_dasharray="2 9") + line(f"M{n(c)} {n(d)}C{n(c + 10)} 190 900 160 926 140", TEAL, 3, stroke_dasharray="2 9") + line(f"M{n(e)} {n(f)}C870 520 930 560 986 566", TEAL, 3, stroke_dasharray="2 9")
    return o


def scene() -> str:
    return _floor() + _wires() + _misc() + _router() + _rack() + _pc(3, 2.2, 1) + _pc(6.3, 2.6, 2) + _pc(1.1, 5.1, 3) + _pc(5.95, 5.4, 1) + _outside() + _links()


CROPS = {"account": "430 200 400 210", "mail": "0 441 381 200", "net": "640 120 324 170", "server": "790 40 381 200", "it": "280 110 667 350"}


def hero() -> str:
    return svg(scene(), "0 0 1200 660", _defs())


def crop(key: str, label: str) -> str:
    x, y, w, h = CROPS.get(key, CROPS["it"]).split()
    return svg(rect(x and int(x) - 5, int(y) - 5, int(w) + 10, int(h) + 10, "#EAF1F7") + scene(), CROPS.get(key, CROPS["it"]), _defs(), label)
