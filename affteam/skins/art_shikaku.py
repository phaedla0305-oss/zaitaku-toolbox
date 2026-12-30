"""働きながら取る資格と給付金の挿絵：真上から見た学習机（手帳の暦・ペン・テキスト、1000x860）。"""
from __future__ import annotations

from .draw import circ, g, grad, line, n, oval, path, radial, rect, svg

VIO, INK, LAV, YEL, PAPER = "#4A46B5", "#24224F", "#E4E3F7", "#FFE24A", "#FFFEFA"
RULE, PINK, MINT = "#C9C8EA", "#F08BA0", "#7CC7B2"


def _defs() -> str:
    return (grad("sp", [(0, "#FFFEFA"), (.94, "#FBFAF2"), (1, "#E6E4DA")], 0, 0, 1, 0) + grad("sv", [(0, "#5F5AD0"), (1, "#3A3694")], 0, 0, 1, 1) + grad("sy", [(0, "#FFF08A"), (.5, "#FFE24A"), (1, "#E5BD12")], 0, 0, 0, 1)
            + grad("sk", [(0, "#4B4870"), (.35, "#2B2950"), (1, "#17152F")]) + radial("sc", [(0, "#7A4A2A"), (.8, "#4F2C17"), (1, "#3A1F10")]) + grad("sm", [(0, "#F3F3FB"), (.5, "#B9B8D6"), (1, "#8583AE")]))


def shadow(x, y, w, h, r=6, a=0) -> str:
    return rect(x + 10, y + 13, w, h, "#2B2870", r, opacity=".16")


def _books() -> str:
    o = ""
    for x, y, w, h, c, d, a in ((46, 34, 270, 370, "#7CC7B2", "#4B9C86", -7), (70, 50, 262, 360, "url(#sv)", "#2D2A78", -3)):
        o += g(shadow(0, 0, w, h) + rect(0, 0, w, h, c, 7) + rect(0, 0, 20, h, d, 5) + rect(w - 5, 4, 5, h - 8, "#FBFAF2") + line(f"M{w - 3.5} 6V{h - 6}", RULE, .8), transform=f"translate({x} {y}) rotate({a})")
    o += g(rect(46, 40, 184, 104, PAPER, 3) + line("M64 66H192M64 86H160", INK, 7) + line("M64 112H210M64 124H178", "#8E8CC4", 3) + rect(46, 170, 184, 5, YEL) + "".join(rect(60 + k * 34, 290 - v, 20, v, c, 2) for k, (v, c) in enumerate(((36, "#8E8CE6"), (58, "#A9A7EE"), (46, "#8E8CE6"), (86, YEL), (70, "#A9A7EE")))) + line("M52 292H232", "#CFCDF5", 3) + line("M66 240L102 216 136 228 170 188 206 198", PAPER, 3)
           + "".join(rect(258, 40 + k * 46, 30, 24, c, 3) + line(f"M268 {52 + k * 46}h14", INK, 2, opacity=".5") for k, c in enumerate((YEL, PINK, MINT, "#A9C9F5"))), transform="translate(70 50) rotate(-3)")
    return o


def _planner() -> str:
    x, y, w, h = 268, 178, 640, 540
    o = g(rect(16, 22, w, h, "#2B2870", 16, opacity=".2") + rect(0, 0, w, h, "#3A3694", 16) + rect(6, 6, w - 12, h - 12, stroke="#6E6ADB", stroke_width=1.6, rx=12, stroke_dasharray="7 5"), transform=f"translate({x} {y})")
    b = "".join(rect(14 - k * 1.5, 14 + k * 2, 304, 512, c, 6) for k, c in enumerate(("#D9D7CC", "#EDEBE2"))) + rect(14, 12, 304, 512, "url(#sp)", 6) + "".join(rect(324 + k * 1.5, 14 + k * 2, 304, 512, c, 6) for k, c in enumerate(("#D9D7CC", "#EDEBE2"))) + rect(322, 12, 304, 512, PAPER, 6)
    # 左：月の暦
    b += line("M34 44H110", INK, 9) + rect(124, 38, 34, 13, VIO, 3) + line("M34 64H300", VIO, 2.4)
    for c in range(7):
        b += rect(34 + c * 38, 74, 36, 14, "#F7D3DA" if c == 6 else ("#D5DCF7" if c == 5 else LAV), 2) + line(f"M{46 + c * 38} 81h12", INK, 2.4, opacity=".55")
    for r in range(5):
        for c in range(7):
            X, Y, k = 34 + c * 38, 92 + r * 56, r * 7 + c
            b += rect(X, Y, 36, 53, "#FFFFFF" if c < 5 else "#F7F6FD", 2, stroke=RULE, stroke_width=1)
            if 1 < k < 33:
                b += line(f"M{X + 5} {Y + 8}h{5 if k < 10 else 8}", "#7876A8", 2.6)
    cell = lambda r, c: (34 + c * 38, 92 + r * 56)
    # 予定：平日の夜の勉強・面談の予約・2週間前の線・試験日
    for r, c, L, col in ((0, 2, 3, "#CFCDF5"), (1, 0, 5, "#CFCDF5"), (2, 0, 3, "#CFCDF5"), (3, 1, 4, "#CFCDF5")):
        X, Y = cell(r, c)
        b += rect(X + 3, Y + 34, 38 * L - 8, 11, col, 5) + line(f"M{X + 10} {Y + 39.5}h{38 * L - 60}", VIO, 2, opacity=".55")
    X, Y = cell(1, 3)
    b += circ(X + 18, Y + 22, 12, YEL) + line(f"M{X + 12} {Y + 22}l5 5 8-10", INK, 3)
    X, Y = cell(2, 3)
    b += line(f"M{X + 2} {Y + 24}H{X + 148}", "#E0526E", 3.4) + line(f"M{X + 140} {Y + 18}l9 6-9 6", "#E0526E", 3.4) + rect(X + 34, Y + 30, 76, 14, "#FBE0E5", 3) + line(f"M{X + 42} {Y + 37}h58", "#E0526E", 3)
    X, Y = cell(4, 2)
    b += line(f"M{X + 2} {Y + 20}C{X + 4} {Y + 2} {X + 36} {Y + 4} {X + 35} {Y + 24}S{X + 4} {Y + 44} {X + 4} {Y + 22}", "#E0526E", 3.2) + path(f"M{X + 18} {Y + 14}l3.4 6.8 7.4 1-5.4 5.2 1.3 7.4-6.7-3.5-6.7 3.5 1.3-7.4-5.4-5.2 7.4-1z", YEL, stroke=INK, stroke_width=1.6)
    b += line("M34 392H300", RULE, 1.4) + "".join(line(f"M34 {412 + k * 22}H300", RULE, 1.2) for k in range(5)) + line("M42 407c10-9 14 4 24-3s18 4 30-2 20 3 34-1", "#5C59A8", 2) + line("M42 429c14-8 18 4 30-3s22 5 40-2 30 2 52-2", "#5C59A8", 2) + line("M42 451c8-8 16 3 26-3s16 3 24-1", "#5C59A8", 2) + rect(214, 402, 86, 74, "#FFF08A", 2) + path("M214 476l86-10v10z", "#E5CB4A") + line("M226 422h58M226 438h44M226 454h50", INK, 3, opacity=".65")
    # 右：受講までの確認表
    b += line("M348 44H472", INK, 9) + line("M348 64H606", VIO, 2.4)
    for k in range(19):
        b += line(f"M348 {88 + k * 22}H606", RULE, 1.1)
    for k, (L, hi, done) in enumerate(((176, 1, 1), (138, 0, 1), (198, 1, 1), (120, 0, 0), (162, 0, 0))):
        Y = 92 + k * 54
        b += rect(350, Y, 26, 26, "#FFFFFF", 5, stroke=INK, stroke_width=3)
        if hi:
            b += path(f"M388 {Y + 8}l{L + 14}-3 2 17-{L + 12} 3z", YEL, opacity=".9")
        b += line(f"M392 {Y + 12}h{L}", INK, 5.4) + line(f"M392 {Y + 29}h{L - 44}", "#8E8CC4", 3)
        if done:
            b += line(f"M354 {Y + 12}l8 9 17-22", VIO, 6)
    b += rect(348, 370, 258, 92, LAV, 8) + "".join(circ(374 + k * 52, 416, 13, VIO if k < 3 else "#FFFFFF", stroke=VIO, stroke_width=3) + (line(f"M{389 + k * 52} 416h22", VIO, 3, stroke_dasharray="1 7" if k > 1 else "none") if k < 4 else "") for k in range(5)) + "".join(line(f"M{364 + k * 52} 442h20", INK, 3, opacity=".6") for k in range(5)) + line("M364 388h92", INK, 4)
    # 綴じのリング・見出しの札・しおり
    for k in range(13):
        Y = 30 + k * 40
        b += circ(304, Y, 5, "#6E6CA6") + circ(336, Y, 5, "#6E6CA6") + rect(302, Y - 5, 36, 8, "url(#sm)", 4) + rect(306, Y - 4, 26, 2, "#FFFFFF", 1)
    for k, c in enumerate((YEL, PINK, MINT, "#A9C9F5", "#CFCDF5")):
        b += path(f"M626 {60 + k * 78}h22q8 0 8 8v44q0 8-8 8h-22z", c) + line(f"M638 {76 + k * 78}v28", INK, 3, opacity=".55")
    b += path("M608 12h14v566l-7-11-7 11z", "#E0526E") + line("M611 16V562", "#F6A9B7", 1.4)
    return o + g(b, transform=f"translate({x} {y})")


def _tools() -> str:
    o = ""
    # マーカー（ふたを外して引いた線つき）
    o += g(rect(8, 12, 214, 30, "#2B2870", 14, opacity=".18") + rect(0, 0, 160, 30, "url(#sy)", 8) + rect(150, 3, 26, 24, "#F6F5FF", 4) + rect(174, 6, 18, 18, "#DEDCF4", 3) + path("M191 8l18 3v8l-18 5z", "#E5BD12") + rect(16, 8, 92, 14, PAPER, 4) + line("M26 15H78", INK, 3.6) + rect(0, 0, 9, 30, "#C9A20C", 4), transform="translate(704 640) rotate(-158)")
    o += g(rect(6, 9, 74, 30, "#2B2870", 10, opacity=".18") + rect(0, 0, 74, 30, "url(#sy)", 8) + rect(8, -7, 58, 8, "#E5BD12", 4), transform="translate(330 752) rotate(9)")
    # シャープペン
    o += g(rect(10, 12, 326, 17, "#2B2870", 8, opacity=".18") + rect(28, 0, 232, 17, "url(#sv)", 6) + rect(28, 3, 232, 3.4, "#A9A7EE", 1.6) + rect(204, 0, 52, 17, INK, 3) + "".join(rect(208 + k * 6, 1, 2.4, 15, "#6E6CA6", 1) for k in range(8)) + rect(0, 3, 14, 11, PAPER, 3) + rect(12, 1, 18, 15, "url(#sm)", 3) + rect(36, -5, 78, 5, "url(#sm)", 2.4) + path("M260 0l34 6v5l-34 6z", "url(#sm)") + rect(293, 7, 14, 3, INK, 1), transform="translate(772 432) rotate(118)")
    # 消しゴムと消しかす
    o += g(rect(7, 9, 92, 44, "#2B2870", 6, opacity=".18") + rect(0, 0, 92, 44, PAPER, 6) + rect(26, 0, 66, 44, VIO, 4) + rect(26, 10, 66, 8, YEL) + line("M40 30h36", PAPER, 4) + path("M0 6q0-6 6-6h8q-10 8-14 20z", "#D9D7CC"), transform="translate(196 640) rotate(-19)")
    o += "".join(g(rect(0, 0, 9, 3.4, "#B9B8D6", 1.7), transform=f"translate({x} {y}) rotate({a})") for x, y, a in ((262, 742, 20), (284, 758, -40), (270, 776, 70), (300, 738, 10), (292, 784, -20)))
    return o


def _cup() -> str:
    o = circ(172, 520, 94, "#2B2870", opacity=".14") + circ(160, 506, 94, "#F3F2FC") + circ(160, 506, 80, stroke="#D2D0EE", stroke_width=2.4) + circ(160, 506, 60, "#DAD8F0") + g(rect(50, -14, 46, 28, stroke="#F3F2FC", stroke_width=12, rx=14) + rect(50, -14, 46, 28, stroke="#CFCDEB", stroke_width=1.4, rx=14), transform="translate(160 506) rotate(148)") + circ(160, 506, 56, "#FFFFFF") + circ(160, 506, 47, "url(#sc)") + path("M126 486c18-20 48-20 66-2-20-8-46-6-66 2z", "#B57D4E", opacity=".6") + line("M140 520c10 10 30 10 40-2s-6-26-22-20-8 18 4 14", "#D9A878", 3, opacity=".8")
    return o + g(rect(0, 0, 96, 9, "url(#sm)", 4) + oval(108, 4.4, 19, 11, "url(#sm)") + oval(108, 4, 13, 7, "#E9E8F6"), transform="translate(84 590) rotate(12)")


def _calc() -> str:
    b = shadow(0, 0, 178, 222, 14) + rect(0, 0, 178, 222, "url(#sk)", 14) + rect(4, 4, 170, 3, "#7E7BB0", 2) + rect(14, 18, 150, 46, "#CFE3C9", 5) + line("M112 30v22M126 30h12v11h-12v11h12M146 30h10v22h-10z", INK, 3.4)
    for r in range(4):
        for c in range(4):
            col = YEL if (r, c) == (3, 3) else ("#6E6ADB" if c == 3 else "#F3F2FC")
            b += rect(15 + c * 38, 80 + r * 34, 32, 26, "#0F0E24", 6) + rect(15 + c * 38, 78 + r * 34, 32, 25, col, 6) + line(f"M{27 + c * 38} {90.5 + r * 34}h8" + ("" if c != 3 else f"m-4-4v8"), INK, 2.6)
    return g(b, transform="translate(786 30) rotate(8)")


def _phone_cards() -> str:
    # スマートフォン（電子申請）と、単語カード、時計
    p = shadow(0, 0, 112, 214, 16) + rect(0, 0, 112, 214, INK, 16) + rect(6, 6, 100, 202, PAPER, 11) + rect(40, 11, 32, 7, INK, 3.5) + rect(6, 26, 100, 32, VIO) + line("M18 42h48", PAPER, 5) + "".join(rect(16, 68 + k * 27, 80, 19, LAV, 4) + line(f"M23 {77.5 + k * 27}h{46 - k * 8}", INK, 3, opacity=".6") for k in range(3)) + rect(16, 156, 80, 26, YEL, 13) + line("M38 169h36", INK, 4) + rect(40, 196, 32, 3.6, INK, 1.8)
    o = g(p, transform="translate(852 596) rotate(11)")
    c = "".join(g(shadow(0, 0, 118, 66, 4) + rect(0, 0, 118, 66, PAPER, 4, stroke=RULE, stroke_width=1.4) + circ(12, 33, 5, "#B9B8D6"), transform=f"rotate({a})") for a in (-13, -5)) + g(rect(0, 0, 118, 66, PAPER, 4, stroke=RULE, stroke_width=1.6) + circ(12, 33, 5, "#B9B8D6") + line("M32 24h62", VIO, 6) + line("M32 44h42", "#8E8CC4", 4), transform="rotate(4)") + circ(10, 32, 17, stroke="#8583AE", stroke_width=4)
    o += g(c, transform="translate(520 762)")
    w = rect(-17, -128, 34, 256, "#3A3694", 9) + "".join(line(f"M-10 {y}h20", "#6E6ADB", 2) for y in (-112, -100, -88, 88, 100, 112)) + circ(5, 8, 47, "#2B2870", opacity=".2") + circ(0, 0, 47, "url(#sm)") + circ(0, 0, 39, PAPER) + "".join(g(line("M0 -34v6", INK, 2.6), transform=f"rotate({k * 30})") for k in range(12)) + line("M0 0L-15 -15", INK, 4.6) + line("M0 0L0 -28", INK, 3) + line("M0 0L20 12", "#E0526E", 1.6) + circ(0, 0, 3.6, INK) + rect(46, -5, 8, 10, "#8583AE", 2)
    return o + g(w, transform="translate(602 88) rotate(74)")


def _cert() -> str:
    b = shadow(0, 0, 196, 136, 4) + rect(0, 0, 196, 136, PAPER, 4) + rect(8, 8, 180, 120, stroke=VIO, stroke_width=2) + rect(12, 12, 172, 112, stroke=RULE, stroke_width=1.4) + line("M62 32h72", INK, 6) + line("M32 54h132M32 68h132M32 82h84", "#B9B8D6", 3) + path("M146 96l-9 32 14-8 12 10-3-32z", "#E0526E") + circ(152, 92, 18, YEL) + circ(152, 92, 12, stroke="#C9A20C", stroke_width=2) + "".join(g(rect(-2, -21, 4, 5, "#E5BD12"), transform=f"translate(152 92) rotate({k * 30})") for k in range(12))
    return g(b, transform="translate(34 712) rotate(-9)")


def scene(ground: bool = True) -> str:
    """ground=False は机の地を描かない（トップでは、ページ側の方眼の上に物だけを置く）"""
    o = "" if not ground else rect(0, 0, 1000, 900, "#EFEEFB") + "".join(line(f"M{x} 0V900", "#E3E1F6", 1.4) for x in range(0, 1000, 40)) + "".join(line(f"M0 {y}H1000", "#E3E1F6", 1.4) for y in range(0, 900, 40))
    return o + _books() + _phone_cards() + _planner() + _calc() + _cup() + _cert() + _tools()


CROPS = {"kyufu": "560 190 590 310", "shiken": "270 176 362 190", "koza": "20 30 486 255", "shikaku": "250 170 667 350"}


def hero() -> str:
    return svg(scene(False), "0 0 1000 900", _defs())


def crop(key: str, label: str) -> str:
    x, y, w, h = map(int, CROPS.get(key, CROPS["shikaku"]).split())
    x = min(x, 1000 - w)
    return svg(scene(), f"{x} {y} {w} {h}", _defs(), label)
