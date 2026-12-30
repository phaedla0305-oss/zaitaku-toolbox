"""離れた実家の手引きの挿絵：緑陰の一軒家と、縁側の手紙（横長 1600x760）。分類ごとの絵は、この1枚から切り出す。"""
from __future__ import annotations

import random

from .draw import blob, circ, g, grad, line, n, oval, path, poly, radial, rect, svg

GREEN, KAKI, INK, KINARI = "#23483A", "#C4562A", "#3A2F27", "#F5EEDF"
WOOD, DARKW, WALL, TILE = "#A9713F", "#5B3A25", "#F3E6CB", "#5D6B6C"


def _defs() -> str:
    return (grad("js", [(0, "#F9E9C8"), (.55, "#FBF3DF"), (1, "#E4EBCF")]) + grad("jg", [(0, "#A9BF7D"), (1, "#7E9C5B")])
            + grad("jr", [(0, "#77868A"), (1, "#4C595B")]) + grad("jw", [(0, "#FBF1DA"), (1, "#E9D6B0")]) + grad("jt", [(0, "#C48A52"), (1, "#8F5A31")])
            + grad("jk", [(0, "#7A5436"), (.5, "#5B3A25"), (1, "#3F2818")], 0, 0, 1, 0) + radial("jl", [(0, "#FFF6D8", .95), (1, "#FFF6D8", 0)])
            + grad("jp", [(0, "#FFFDF5"), (1, "#F6EBD2")], 0, 0, 1, 1) + grad("jc", [(0, "#5E8E86"), (1, "#345E58")]) + grad("ji", [(0, "#F7DFA9"), (1, "#E9B96B")]))


def _back() -> str:
    o = rect(0, -160, 1600, 920, "url(#js)") + circ(1120, 150, 250, "url(#jl)")
    o += path("M0 330C120 250 230 240 340 290S560 200 720 236 930 170 1080 226 1300 190 1420 236 1540 220 1600 250V560H0Z", "#D3DDBE")
    o += path("M0 372C140 320 260 330 380 350S640 290 800 320 1040 270 1190 312 1450 280 1600 330V580H0Z", "#B9CB9C")
    rnd = random.Random(4)
    for i in range(46):  # 山すその木立
        x = i * 36 + rnd.uniform(-8, 8)
        o += path(blob(x, 392 + rnd.uniform(-10, 12), rnd.uniform(20, 32), rnd.uniform(16, 28), rnd, 7), ("#9DB77F", "#8DAA6F", "#A8C08B")[i % 3])
    # 遠くの家々と電柱
    for x, w, c in ((1240, 52, "#8C7A66"), (1318, 40, "#7C8A8B"), (1390, 60, "#8C7A66"), (110, 48, "#7C8A8B")):
        o += rect(x, 396, w, 26, "#F1E4C9") + poly([(x - 8, 398), (x + 8, 378), (x + w - 8, 378), (x + w + 8, 398)], c) + rect(x + 8, 404, 9, 9, "#C9A56B")
    for x in (1290, 1470):
        o += line(f"M{x} 424V312M{x - 14} 322H{x + 14}M{x - 11} 332H{x + 11}", "#8B7B68", 3)
    o += line("M1290 322C1350 344 1410 344 1470 322M1470 322C1520 340 1570 342 1610 334M1290 322C1220 346 1160 350 1100 346", "#8B7B68", 1.2)
    # 田畑
    o += path("M0 420C300 404 900 410 1600 418V640H0Z", "url(#jg)")
    for k in range(7):
        y = 428 + k * k * 1.7
        o += line(f"M1130 {n(y)}C1300 {n(y - 3)} 1450 {n(y - 2)} 1600 {n(y + 2)}", "#C5D59B" if k % 2 else "#93AE6B", 2 + k * .7)
    o += path("M1180 424L1600 446V470L1150 428Z", "#D9CB9C", opacity=".8")
    return o


def _roof(x0, x1, y0, X0, X1, y1, rows, cols, seed) -> str:
    """瓦屋根：棟（x0-x1,y0）から軒（X0-X1,y1）まで、丸瓦の並びを描く"""
    o = poly([(x0, y0), (x1, y0), (X1, y1), (X0, y1)], "url(#jr)")
    for c in range(cols + 1):
        t = c / cols
        o += line(f"M{n(x0 + (x1 - x0) * t)} {n(y0)}L{n(X0 + (X1 - X0) * t)} {n(y1)}", "#3E4A4C", 1.5, opacity=".75")
        if c < cols:
            u = (c + .35) / cols
            o += line(f"M{n(x0 + (x1 - x0) * u)} {n(y0 + 2)}L{n(X0 + (X1 - X0) * u)} {n(y1 - 2)}", "#95A3A5", 1.4, opacity=".55")
    for r in range(1, rows):
        t = r / rows
        a, b, y = x0 + (X0 - x0) * t, x1 + (X1 - x1) * t, y0 + (y1 - y0) * t
        w = (b - a) / cols
        d = f"M{n(a)} {n(y)}" + "".join(f"q{n(w / 2)} {n(5)} {n(w)} 0" for _ in range(cols))
        o += line(d, "#374244", 1.6, opacity=".7")
    w = (X1 - X0) / cols
    o += "".join(circ(X0 + w * (c + .5), y1 + 1, w * .3, "#4C595B", stroke="#2F393B", stroke_width=1.2) for c in range(cols))
    return o


def _shoji(x, y, w, h, cols=3, rows=5, lit=True) -> str:
    o = rect(x, y, w, h, "url(#ji)" if lit else "#F6EFDC") + rect(x, y, w, h, stroke=DARKW, stroke_width=3.4)
    o += "".join(line(f"M{n(x + w * c / cols)} {y}V{y + h * .74:.0f}", "#8A5E3A", 1.5) for c in range(1, cols))
    o += "".join(line(f"M{x} {n(y + h * .74 * r / rows)}H{x + w}", "#8A5E3A", 1.5) for r in range(1, rows + 1))
    return o + rect(x + 2, y + h * .74, w - 4, h * .26 - 2, "#B98350") + line(f"M{x + 5} {n(y + h * .87)}H{x + w - 5}", "#8A5E3A", 1.3)


def _house() -> str:
    o = oval(780, 512, 390, 22, "#4F6B3C", opacity=".45")
    # 壁と柱
    o += rect(500, 352, 560, 150, "url(#jw)") + rect(500, 352, 560, 22, "#6B4A30", opacity=".35")
    # 小屋裏の破風と煙出し
    o += rect(596, 196, 390, 16, "#3E4A4C", 4) + "".join(rect(598 + k * 26, 192, 24, 9, "#66757A", 4) for k in range(15)) + path("M586 214q-6-30 14-28l8 26zM996 214q6-30-14-28l-8 26z", "#3E4A4C")
    o += _roof(600, 982, 210, 462, 1120, 330, 8, 34, 1)
    o += path("M462 330L600 210L612 210L486 330Z", "#4C595B") + path("M1120 330L982 210L970 210L1096 330Z", "#3E4A4C")
    o += rect(478, 332, 626, 10, "#8A5E3A") + rect(478, 339, 626, 4, "#5B3A25")
    # 座敷の障子と、開いた引き戸の奥のあかり
    o += rect(536, 372, 300, 112, "#4A3020")
    for k in range(5):
        o += _shoji(538 + k * 60, 374, 58, 108, lit=k not in (2,)) if k != 2 else ""
    o += rect(658, 374, 58, 108, "#F0C478") + rect(658, 456, 58, 26, "#A9B26B") + line("M658 464H716M676 456V482", "#5F6E37", 2) + rect(672, 440, 34, 5, WOOD, 1) + line("M676 445V456M702 445V456", DARKW, 3) + line("M687 374V392", INK, 1.6) + path("M672 392h30l6 14h-42z", "#FFF3CF") + rect(698, 408, 16, 26, KINARI) + line("M701 414h10M701 420h10M701 426h6", KAKI, 1.4)
    o += "".join(rect(x, 342, 9, 160, "#5B3A25") + rect(x, 342, 3, 160, "#8A5E3A") for x in (498, 532, 834, 936, 1054))
    # 玄関：格子戸と表札・灯り
    o += rect(846, 380, 88, 120, "#5B3A25") + rect(852, 386, 37, 112, "#E9C98F") + rect(892, 386, 37, 112, "#E3BE7E") + "".join(line(f"M{855 + k * 6.2:.1f} 388V484", "#6B4427", 2.2) for k in range(6)) + "".join(line(f"M{895 + k * 6.2:.1f} 388V484", "#6B4427", 2.2) for k in range(6)) + line("M852 430H889M892 430H929M852 484H929", "#6B4427", 3) + rect(841, 368, 98, 13, "#8A5E3A", 2)
    o += rect(946, 398, 13, 30, "#EBD7AC", 1) + line("M952.5 403V422", INK, 2) + rect(946, 374, 14, 18, "#FFF3CF", 3, stroke=DARKW, stroke_width=1.6)
    # 台所の窓・メーター・雨どい
    o += rect(972, 396, 70, 50, "#CFE0D2") + rect(972, 396, 70, 50, stroke="#8A5E3A", stroke_width=5) + line("M1007 396V446", "#8A5E3A", 4) + line("M980 434L996 404M1014 436L1032 402", "#F6FBF2", 3, opacity=".8") + "".join(line(f"M{978 + k * 9} 450V462", "#8A5E3A", 2) for k in range(8)) + line("M972 462H1042", "#8A5E3A", 3)
    # 縁側のひさし・縁側・沓脱石
    o += _roof(516, 850, 342, 488, 872, 368, 2, 26, 2) + rect(488, 368, 384, 6, "#8A5E3A")
    o += rect(504, 482, 340, 13, "url(#jt)") + line("M504 484H844", "#E3B27A", 2) + "".join(line(f"M{524 + k * 32} 484V494", "#7A4B29", 1.1) for k in range(10)) + "".join(rect(x, 494, 8, 16, "#5B3A25") for x in (512, 590, 668, 746, 826)) + rect(504, 495, 340, 15, "#3F2818", opacity=".4")
    o += path("M640 512q4-12 20-12h44q16 0 20 12z", "#B4AE9E") + path("M640 512q4-12 20-12h44q8 0 13 4-40-2-60 8z", "#CFCABB") + path("M664 500h14v-5h-11zM682 500h14l-3-5h-11z", KAKI)
    o += line("M1112 340V350L1066 360V500", "#8B9A97", 5) + rect(840, 500, 100, 9, "#BDB6A4", 2) + rect(828, 508, 124, 8, "#A8A08D", 2)
    # 風鈴・すだれ・縁側の座布団と湯のみ
    o += line("M600 374V388", INK, 1.2) + path("M591 398a9 9 0 0 1 18 0z", "#9CCBD0") + line("M600 398V408", INK, 1) + rect(595, 408, 10, 18, KINARI, 1) + line("M598 412V422", KAKI, 1.6)
    o += rect(548, 474, 40, 9, KAKI, 4) + rect(548, 474, 40, 4, "#DE7A4C", 3) + rect(596, 473, 12, 10, "#5E8E86", 2)
    return o


def _garden() -> str:
    rnd = random.Random(12)
    o = ""
    for x, y, rx, ry in ((1078, 484, 46, 34), (1122, 498, 40, 26), (454, 490, 44, 32), (500, 504, 30, 18)):  # 庭木
        o += path(blob(x, y, rx, ry, rnd, 10, .1), "#456F45") + path(blob(x - 6, y - 8, rx * .74, ry * .62, rnd, 9, .14), "#5F8A55") + path(blob(x - 12, y - 14, rx * .4, ry * .34, rnd, 7, .14), "#83A76C")
        o += "".join(circ(x + rnd.uniform(-rx * .7, rx * .7), y + rnd.uniform(-ry * .7, ry * .5), 3, ("#E8A0A0", "#F6E3E0")[k % 2]) for k in range(7))
    # 柿の木
    o += path("M1196 512C1204 462 1196 430 1206 396L1218 396C1216 440 1222 470 1224 512Z", "#6B4A30") + line("M1208 430C1190 408 1176 398 1160 390M1214 420C1236 396 1252 388 1266 382M1210 404C1206 380 1200 366 1194 354", "#6B4A30", 6)
    for x, y, r in ((1160, 382, 34), (1200, 350, 40), (1248, 372, 36), (1216, 396, 34), (1180, 408, 26), (1262, 402, 24)):
        o += path(blob(x, y, r * 1.1, r * .8, rnd, 9), "#6E9150") + path(blob(x - 6, y - 7, r * .7, r * .45, rnd, 8), "#8DAE66")
    for x, y in ((1150, 392), (1172, 372), (1192, 400), (1206, 344), (1226, 378), (1246, 356), (1260, 390), (1218, 412), (1184, 352), (1270, 408), (1164, 414)):
        o += circ(x, y, 7.4, "#DD6B2C") + circ(x - 2, y - 2.4, 2.4, "#F6A467") + path(f"M{x - 5} {y - 5}q5-5 10 0q-5 3-10 0z", "#4F6B3C")
    # 道・石垣・門柱・郵便受け
    o += path("M880 516C900 560 1010 580 1100 640H820C840 590 838 560 846 516Z", "#E3D3A8") + "".join(oval(872 + k * 14 + (k % 2) * 16, 530 + k * 17, 17 + k * 2.4, 5 + k * .9, "#C9BC98") + oval(870 + k * 14 + (k % 2) * 16, 528.6 + k * 17, 14 + k * 2.2, 3.4 + k * .7, "#DBD0B0") for k in range(6))
    for r in range(3):  # 石垣
        x = 1010 + (r % 2) * 12
        while x < 1600:
            w = rnd.uniform(30, 52)
            o += rect(x, 556 + r * 22, w - 3, 20, rnd.choice(("#A7A18F", "#B8B2A0", "#979280", "#C3BDAB")), 6) + line(f"M{n(x + 6)} {560 + r * 22}H{n(x + w - 12)}", "#D6D1C0", 1.6, opacity=".7")
            x += w
    o += "".join(path(blob(1020 + k * 34, 550 + rnd.uniform(-3, 4), 26, 12, rnd, 8), ("#5F8A55", "#78A05F", "#4F7A4B")[k % 3]) for k in range(18))
    o += rect(1052, 510, 9, 90, DARKW) + rect(1030, 484, 54, 38, KAKI, 5) + path("M1030 494q0-14 14-14h26q14 0 14 14z", "#DE7A4C") + rect(1040, 500, 34, 5, "#6E2F14", 2) + path("M1058 490l22-16 10 13-22 14z", "#FFFDF5") + line("M1061 490l15 -1 6 -10", "#C9B48A", 1.3)
    # 草・自転車
    for k in range(70):
        x, y = rnd.uniform(420, 860), rnd.uniform(522, 600)
        o += line(f"M{n(x)} {n(y)}l{n(rnd.uniform(-4, 0))} {n(-rnd.uniform(6, 13))}M{n(x)} {n(y)}l{n(rnd.uniform(1, 5))} {n(-rnd.uniform(5, 11))}", ("#5F8A55", "#9DBB6D", "#4F7A4B")[k % 3], 1.7)
    for k in range(26):
        o += circ(rnd.uniform(430, 830), rnd.uniform(530, 598), 2.4, ("#FFF6D8", "#E8A04E", "#F2C8B8")[k % 3])
    return o


def _tree() -> str:
    """手前の大きな楠。葉のかたまりを重ね、木もれ日を落とす"""
    rnd = random.Random(7)
    o = path("M150 640C176 540 160 440 150 352C130 300 96 268 60 240L92 226C126 250 150 270 170 300C176 250 176 210 166 150L204 148C208 200 210 240 214 286C240 246 280 222 324 206L338 228C290 254 252 290 240 344C236 440 256 540 292 640Z", "url(#jk)")
    o += "".join(line(d, "#8E6645", 2.4, opacity=".6") for d in ("M176 620C196 530 186 450 178 372", "M214 628C222 540 214 440 212 350", "M246 620C238 560 232 500 226 430", "M196 300C196 250 194 210 188 170"))
    lay = (("#2E5A41", 30, 0, 0), ("#3F7350", 34, -8, -12), ("#5E9160", 28, -16, -24), ("#8DB574", 20, -22, -34))
    cen = [(rnd.uniform(-40, 470), rnd.uniform(-190, 210)) for _ in range(50)] + [(rnd.uniform(-30, 90), rnd.uniform(180, 300)) for _ in range(7)] + [(rnd.uniform(330, 600), rnd.uniform(-170, 100)) for _ in range(13)]
    cen = [(x, y) for x, y in cen if x < 440 or y < -90]  # 幹から離れて浮いて見える葉は描かない
    for c, r, dx, dy in lay:
        for x, y in cen:
            s = r + rnd.uniform(4, 34)
            if c == "#8DB574" and rnd.random() < .45:
                continue
            o += path(blob(x + dx, y + dy, s * 1.35, s * .9, rnd, 9, .2), c)
    for k in range(120):  # 一枚ずつの葉
        x, y = rnd.choice(cen)
        x, y = x + rnd.uniform(-70, 70), y + rnd.uniform(-46, 50)
        o += g(path("M0 0Q5-6 13 0Q5 6 0 0Z", ("#A9CB87", "#C4DC9B", "#2E5A41", "#5E9160")[k % 4]), transform=f"translate({n(x)} {n(y)}) rotate({rnd.randint(0, 360)})")
    o += oval(270, 622, 300, 34, "#4F6B3C", opacity=".4")
    return o


def _letter() -> str:
    """手前の縁側に置いた手紙・封筒・鍵・湯のみ・ペン"""
    o = rect(0, 632, 1600, 128, "url(#jt)") + rect(0, 632, 1600, 5, "#E9BC86")
    for y, c in ((664, "#8A5630"), (704, "#7A4B29")):
        o += line(f"M0 {y}H1600", c, 3) + line(f"M0 {y + 3}H1600", "#D9A066", 1.4)
    for x, y, w in ((60, 648, 220), (420, 684, 260), (980, 650, 200), (1240, 690, 260), (160, 730, 300), (760, 738, 240)):
        o += line(f"M{x} {y}c{w // 3}-5 {w // 2} 6 {w} 0", "#8A5630", 1.3, opacity=".7")
    o += oval(500, 640, 130, 8, "#5B3A25", opacity=".35")
    # 便箋（罫線と手書きの筆跡）
    rnd = random.Random(3)
    o += path("M340 736L392 604L596 610L570 742Z", "#5B3A25", opacity=".25") + path("M330 730L386 598L590 604L560 736Z", "url(#jp)")
    for k in range(7):
        y = 616 + k * 16
        x0, x1 = 392 - k * 6.6, 578 - k * 3.6
        o += line(f"M{n(x0)} {y}L{n(x1)} {y + 4}", "#D8C49A", 1.3)
        x = x0 + 6
        end = x1 - (70 if k == 6 else 14)
        d = f"M{n(x)} {y - 3}"
        while x < end:
            s = rnd.uniform(5, 11)
            d += f"q{n(s / 2)} {n(rnd.uniform(-8, 1))} {n(s)} {n(rnd.uniform(-1, 1.4))}"
            x += s + .4
        o += line(d, "#3D5A6C", 1.6, opacity=".85")
    # 封筒：郵便番号の枠・切手（家の絵）・消印
    o += path("M612 742L632 612L858 604L872 734Z", "#5B3A25", opacity=".25") + path("M602 734L622 604L848 596L862 726Z", "#EFD9AE") + path("M602 734L622 604L848 596L862 726Z", stroke="#C9A86C", stroke_width=1.6) + path("M622 604L740 664L848 596", stroke="#D3B57C", stroke_width=2)
    o += "".join(poly([(716 + k * 15, 612 - k * .5), (727 + k * 15, 611.6 - k * .5), (728 + k * 15, 626 - k * .5), (717 + k * 15, 626.4 - k * .5)], "#FFFDF5", stroke=KAKI, stroke_width=1.5) for k in range(7))
    o += g(rect(0, 0, 44, 54, "#FFFDF5") + "".join(circ(x, y, 2, "#EFD9AE") for x in range(0, 46, 6) for y in (0, 54)) + "".join(circ(x, y, 2, "#EFD9AE") for y in range(0, 56, 6) for x in (0, 44)) + rect(5, 5, 34, 44, "#BFD3A0") + poly([(9, 28), (22, 17), (35, 28)], TILE) + rect(13, 28, 18, 12, WALL) + rect(19, 31, 6, 9, KAKI) + rect(5, 40, 34, 9, "#7E9C5B") + circ(32, 12, 4, "#F6B25E"), transform="translate(638 616) rotate(-3)")
    o += g(circ(0, 0, 21, stroke=INK, stroke_width=1.8) + circ(0, 0, 14, stroke=INK, stroke_width=1.2) + line("M-21 -4H21M-21 5H21", INK, 1.2), transform="translate(690 640) rotate(-14)", opacity=".5")
    o += line("M704 660L816 655M708 676L832 670M716 692L796 688", INK, 2.6, opacity=".75")
    # 万年筆
    o += g(rect(4, 5, 190, 11, "#5B3A25", 5, opacity=".3") + rect(0, 0, 118, 11, GREEN, 5) + rect(0, 1.6, 118, 3, "#5E8E72", 1.5) + rect(112, -1, 9, 13, "#E0B45C", 2) + rect(120, 1, 44, 9, "#2D3B36", 3) + path("M164 1.5L190 5.5L164 9.5Z", "#E0B45C") + rect(10, -3, 40, 3.4, "#E0B45C", 1.7), transform="translate(420 742) rotate(-33)")
    # 鍵と名札
    o += oval(964, 690, 74, 9, "#5B3A25", opacity=".28") + line("M930 668C914 640 958 634 950 662", "#8B7B68", 3) + circ(972, 672, 17, stroke="#D0A045", stroke_width=7) + g(rect(0, -4.4, 64, 9, "#D0A045", 3) + rect(44, 3, 7, 14, "#D0A045", 1) + rect(55, 3, 6, 10, "#D0A045", 1) + rect(2, -3, 58, 2.4, "#F2D48E", 1), transform="translate(988 676) rotate(9)")
    o += g(rect(0, 0, 62, 34, KINARI, 4) + circ(8, 17, 4, "#C48A52") + rect(0, 0, 62, 34, stroke="#C9A86C", stroke_width=1.4, rx=4) + line("M20 13H52M20 22H42", INK, 2.6), transform="translate(884 678) rotate(-13)")
    # 湯のみと茶托、柿の実
    o += oval(1172, 700, 74, 13, "#5B3A25", opacity=".35") + oval(1166, 693, 68, 13, "#6E3B22") + oval(1166, 690, 62, 10, "#8A4B2B") + path("M1126 616H1206C1208 654 1200 684 1186 690H1146C1132 684 1124 654 1126 616Z", "url(#jc)") + oval(1166, 616, 40, 9, "#7FAAA0") + oval(1166, 618, 34, 6.6, "#A8B457") + path("M1127 640C1148 652 1184 650 1206 638L1204 652C1182 662 1148 662 1128 654Z", "#E9E0C6", opacity=".8") + line("M1152 602c-8-12 8-18 0-32M1178 602c-8-12 8-18 0-32", "#FFFDF5", 3.4, opacity=".75")
    for x, y, r in ((1296, 684, 30), (1350, 694, 26)):
        o += oval(x + 4, y + r * .8, r, 6, "#5B3A25", opacity=".35") + oval(x, y, r, r * .84, "#DD6B2C") + oval(x - r * .3, y - r * .3, r * .32, r * .2, "#F6A467") + path(f"M{x - 13} {y - r * .72:.0f}q13-11 26 0q-3 8-13 6q-10 2-13-6z", "#5F7A3F") + line(f"M{x} {y - r * .8:.0f}v-9", DARKW, 4)
    return o


def _papers() -> str:
    """右手前：登記の書類・朱肉と印鑑・電卓（相続と税金の絵に使う）"""
    o = path("M1424 744L1436 612L1588 606L1600 736V760Z", "#5B3A25", opacity=".28") + path("M1416 736L1428 604L1580 598L1594 728Z", "#FFFDF5") + path("M1416 736L1428 604L1580 598L1594 728Z", stroke="#D8C49A", stroke_width=1.4)
    o += line("M1470 618L1538 615", GREEN, 5) + "".join(line(f"M{1440 - k * .9:.0f} {634 + k * 13}L{1572 + k * .9:.0f} {629 + k * 13}", "#C9BC98", 1.5) for k in range(7)) + line("M1476 634L1470 712M1530 632L1532 710", "#C9BC98", 1.5) + "".join(line(f"M{1484} {641 + k * 13}l{34 - (k % 3) * 8} -1.4", INK, 2.2, opacity=".6") for k in range(6)) + circ(1556, 700, 12, stroke=KAKI, stroke_width=2.6) + line("M1551 696h10M1556 692v15M1551 703h10", KAKI, 1.8)
    return o


def scene(parts: str = "bhgtlp") -> str:
    """b=背景 h=家 g=庭 t=楠 l=手紙と縁側 p=書類。切り出しでは、写らない部品を省いてファイルを軽くする"""
    f = {"b": _back, "h": _house, "g": _garden, "t": _tree, "l": _letter, "p": _papers}
    return "".join(f[k]() for k in parts)


CROPS = {"touki": ("1240 575 360 185", "bglp"), "zei": ("860 560 390 200", "bgl"), "kanri": ("440 180 724 380", "bhgt"),
         "baikyaku": ("840 300 514 270", "bhg"), "jikka": ("300 440 610 320", "bhgtl")}


def hero() -> str:
    return svg(scene(), "0 -160 1600 920", _defs())


def crop(key: str, label: str) -> str:
    box, parts = CROPS.get(key, CROPS["jikka"])
    return svg(scene(parts), box, _defs(), label)


STAGES = {"stage-ima": ("590 505 340 255", "bglh"), "stage-kaeru": ("790 330 330 248", "bhg"), "stage-akiya": ("430 170 440 330", "bhg"), "stage-souzoku": ("1290 548 283 212", "bglp")}


def extra() -> dict:
    """トップの時点ごとの場面と、分類の一覧の絵"""
    return {**{k: svg(scene(p), b, _defs()) for k, (b, p) in STAGES.items()}, **{f"topic-{k}": crop(k, "") for k in CROPS}}
