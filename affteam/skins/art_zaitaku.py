"""在宅ワーク道具箱の挿絵：夜の在宅の机と道具（横長 1600x720）。分類ごとの絵は、この1枚から切り出す。"""
from __future__ import annotations

from .draw import circ, g, grad, line, n, oval, path, poly, radial, rect, svg

NAVY, INK, CREAM, PAPER, ORANGE, WOOD = "#17305A", "#0C1E3C", "#FBEFD8", "#FFF9EC", "#EE7B22", "#D9833B"
MID, SKY, SHADE = "#27487C", "#3D629B", "#E6D3AE"


def _defs() -> str:
    return (grad("zt", [(0, "#F2A75C"), (1, "#D9833B")]) + grad("zf", [(0, "#B8642A"), (1, "#8C4517")])
            + grad("zs", [(0, "#0F2850"), (.55, "#3B5C93"), (1, "#F0A263")]) + grad("zc", [(0, "#FFFDF6"), (1, "#EAD8B6")], 0, 0, 1, 1)
            + grad("zb", [(0, "#F58B32"), (1, "#CC5C10")]) + grad("zg", [(0, "#24457A"), (1, "#112549")])
            + grad("zl", [(0, "#FFD9A0", .55), (1, "#FFD9A0", 0)]) + radial("zr", [(0, "#FFC98A", .42), (1, "#FFC98A", 0)])
            + '<clipPath id="zw"><rect x="652" y="52" width="336" height="252"/></clipPath>'
            '<pattern id="zp" width="24" height="24" patternUnits="userSpaceOnUse"><circle cx="12" cy="12" r="2.6" fill="#B98E4F"/><circle cx="12" cy="11.2" r="2.2" fill="#8F6530"/></pattern>')


def _window() -> str:
    o = rect(636, 36, 368, 284, INK, 4) + rect(644, 44, 352, 268, CREAM, 3)
    city = rect(652, 52, 336, 252, "url(#zs)") + circ(918, 104, 22, "#FFF3D8") + circ(909, 98, 19, "#13305F")
    for x, y in ((690, 84), (742, 70), (800, 96), (856, 74), (706, 128), (962, 80), (776, 132), (880, 140)):
        city += circ(x, y, 1.7, "#FFF3D8", opacity=".85")
    for x, y, w, c in ((652, 214, 62, "#2A4B80"), (708, 186, 48, "#32558D"), (834, 178, 58, "#2F5189"), (930, 200, 60, "#2A4B80")):
        city += rect(x, y, w, 120, c)
    # マンション：窓の明かり・屋上のアンテナ・引き込み線
    city += rect(752, 160, 92, 150, "#17305A") + rect(746, 154, 104, 9, "#0F2447") + rect(872, 206, 70, 104, "#1B3866") + rect(867, 200, 80, 8, "#0F2447")
    lit = {(0, 1), (1, 0), (1, 3), (2, 2), (3, 1), (3, 3), (4, 0)}
    for r in range(6):
        for c in range(4):
            on = (r, c) in lit
            city += rect(761 + c * 20, 172 + r * 23, 12, 13, "#FFC46B" if on else "#2C4D82", 1)
            if on:
                city += rect(761 + c * 20, 172 + r * 23, 6, 13, "#FFE0A8", 1)
        city += line(f"M757 {188 + r * 23}H839", "#0F2447", 1.6)
    for r in range(4):
        for c in range(3):
            city += rect(880 + c * 20, 216 + r * 22, 11, 11, "#FFC46B" if (r + c) % 3 == 0 else "#2C4D82", 1)
    city += line("M776 154V118M762 126H790M766 134H786M770 142H782", CREAM, 2.4) + line("M652 172C720 196 780 150 850 176S950 196 990 168", INK, 2.2) + line("M652 186C720 210 790 164 850 188S950 210 990 184", INK, 1.6)
    o += g(city, clip_path="url(#zw)") + rect(816, 52, 8, 252, CREAM) + rect(652, 176, 336, 7, CREAM) + rect(820, 52, 2, 252, SHADE)
    o += rect(626, 308, 388, 14, CREAM, 3) + rect(626, 318, 388, 6, SHADE, 2)
    # カーテン
    for x0, s in ((612, 1), (1028, -1)):
        o += path(f"M{x0} 22C{x0 + 8 * s} 120 {x0 - 4 * s} 220 {x0 + 2 * s} 344H{x0 + 50 * s}C{x0 + 40 * s} 250 {x0 + 62 * s} 140 {x0 + 58 * s} 22Z", "#F0DDB8")
        for k in (14, 28, 42):
            o += line(f"M{x0 + k * s} 24C{x0 + (k + 4) * s} 130 {x0 + (k - 6) * s} 230 {x0 + (k - 2) * s} 342", "#CFB482", 2)
    return o + rect(586, 14, 468, 9, "#C98945", 4) + circ(586, 18, 9, ORANGE) + circ(1054, 18, 9, ORANGE)


def _pegboard() -> str:
    o = rect(1096, 46, 470, 308, INK, 6, opacity=".5") + rect(1088, 36, 470, 308, "#D8A964", 6) + rect(1096, 44, 454, 292, "#E7BE7E", 3) + rect(1098, 46, 450, 288, "url(#zp)")
    def hook(x, y):
        return line(f"M{x} {y - 14}V{y}q0 8 8 8", "#6D7F9C", 5) + circ(x, y - 14, 5, "#94A5BF")
    # LANケーブルの束
    o += hook(1156, 84)
    for i, c in enumerate(("#1F4E9A", "#2C62B8", "#1F4E9A", "#3B74CC", "#2C62B8")):
        o += oval(1160, 142, 35 + i * 5, 46 + i * 4.4, stroke=c, stroke_width=5.4)
    o += rect(1146, 176, 28, 20, CREAM, 3) + line("M1149 183H1171M1149 189H1171", "#CFB482", 2) + line("M1190 172C1204 196 1194 212 1206 224", "#2C62B8", 5.4)
    o += g(rect(-9, 0, 18, 26, "#EAF1FB", 2, stroke="#8CA4C8", stroke_width=2) + "".join(rect(-6 + k * 3.2, 14, 1.8, 10, "#E0A43C") for k in range(4)) + rect(-4, -3, 8, 7, "#8CA4C8", 1), transform="translate(1208 222) rotate(-10)")
    # ヘッドセット
    o += hook(1296, 74) + line("M1254 142C1250 74 1350 74 1346 142", INK, 11) + line("M1254 142C1250 78 1350 78 1346 142", "#3D629B", 4)
    for x, s in ((1244, 1), (1336, 1)):
        o += rect(x, 132, 22, 46, "#22406F", 9) + rect(x + (14 if x < 1300 else -4), 137, 12, 36, ORANGE, 6)
    o += line("M1256 176C1258 204 1280 206 1294 204", INK, 5) + rect(1288, 198, 24, 12, INK, 6)
    # 巻き尺・ドライバー・ニッパー・鍵
    o += hook(1404, 80) + rect(1378, 88, 52, 52, ORANGE, 12) + circ(1404, 114, 17, CREAM) + circ(1404, 114, 6, INK) + rect(1424, 128, 34, 10, "#FFE39A") + "".join(line(f"M{1430 + k * 6} 128v{6 if k % 2 else 4}", INK, 1.4) for k in range(5)) + rect(1456, 124, 5, 18, "#94A5BF", 1)
    o += hook(1492, 76) + rect(1484, 84, 18, 52, "#C2410C", 7) + line("M1489 92V128M1497 92V128", "#F28C4E", 2.4) + rect(1490, 136, 6, 54, "#B9C6D9") + path("M1488 190h10l-3 12h-4z", "#94A5BF")
    o += hook(1246, 222) + circ(1250, 246, 16, stroke="#E0A43C", stroke_width=6) + rect(1246, 262, 8, 42, "#E0A43C") + path("M1254 280h12v7h-12zM1254 292h9v7h-9z", "#E0A43C")
    # 年末のカレンダー
    o += rect(1306, 206, 116, 118, "#B98E4F", 4) + rect(1302, 200, 116, 118, PAPER, 4) + path("M1302 204a4 4 0 0 1 4-4H1414a4 4 0 0 1 4 4V228H1302Z", ORANGE)
    o += "".join(circ(1322 + k * 25, 200, 4, INK) for k in range(4))
    for r in range(5):
        for c in range(7):
            k = r * 7 + c
            if k < 2 or k > 32:
                continue
            o += rect(1310 + c * 15, 236 + r * 16, 9, 8, ORANGE if r == 4 and c > 1 else ("#C9D3E2" if c not in (0, 6) else "#F1C39B"), 1.5)
    o += line("M1334 296C1352 288 1400 290 1408 302S1370 316 1338 308 1322 300 1340 295", "#C2410C", 2.6)
    # 変換プラグとパスポート（海外）
    o += rect(1452, 226, 74, 96, "#0F2447", 5) + rect(1448, 222, 74, 96, "#1F4E9A", 5) + circ(1485, 262, 17, stroke="#F6C766", stroke_width=2.6) + line("M1468 262H1502M1485 245C1474 256 1474 268 1485 279C1496 268 1496 256 1485 245", "#F6C766", 2) + rect(1466, 290, 38, 4, "#F6C766", 1) + rect(1472, 299, 26, 3, "#F6C766", 1) + line("M1478 222V208", "#94A5BF", 4)
    return o


def _router() -> str:
    o = oval(292, 560, 172, 9, INK, opacity=".35")
    # 光の終端装置（ONU）
    o += rect(178, 474, 58, 86, "url(#zc)", 6) + rect(178, 474, 10, 86, "#D9C49A", 5) + "".join(circ(199, 490 + k * 12, 3, c) for k, c in enumerate(("#35A56B", "#35A56B", ORANGE, "#CDBB94")))
    o += "".join(rect(208, 488 + k * 12, 18, 3, "#CDBB94", 1) for k in range(4)) + "".join(rect(194, 540 + k * 4, 32, 1.6, "#CDBB94") for k in range(4))
    # ホームルーター
    o += path("M262 392q0-22 22-22h54q22 0 22 22v150q0 18-18 18h-62q-18 0-18-18Z", "url(#zc)") + path("M262 392q0-22 22-22h8q-16 4-16 24v148q0 14 10 18h-6q-18 0-18-18Z", "#D9C49A", opacity=".8")
    o += rect(300, 392, 22, 3.4, "#C3AD80", 1.7) + "".join(circ(311, 414 + k * 17, 4, c) for k, c in enumerate(("#35A56B", "#35A56B", ORANGE))) + "".join(rect(292, 482 + k * 8, 38, 3, "#CDB88C", 1.5) for k in range(7)) + oval(311, 556, 46, 5, "#BFA673")
    # 電波
    for k, r in enumerate((26, 46, 66)):
        o += line(f"M{n(311 - r * .72)} {n(352 - r * .62)}A{r} {r} 0 0 1 {n(311 + r * .72)} {n(352 - r * .62)}", ORANGE, 8 - k, opacity=f"{1 - k * .22:.2f}")
    # 配線：壁のコンセント・LAN
    o += rect(52, 424, 62, 76, SHADE, 5) + rect(48, 420, 62, 76, CREAM, 5) + rect(58, 430, 42, 26, "#F2E2C2", 3) + line("M70 438V448M86 438V448", INK, 3.4) + rect(64, 466, 28, 20, INK, 2) + rect(70, 470, 16, 9, "#E0A43C", 1)
    o += line("M78 476C80 540 120 548 178 536", "#2C62B8", 6) + line("M78 474C80 536 120 543 178 531", "#7FA5DD", 1.6) + line("M236 540C246 552 252 548 262 540", ORANGE, 6)
    return o


def _laptop() -> str:
    o = oval(770, 560, 210, 10, INK, opacity=".35")
    o += path("M660 508L640 560H662L682 512ZM880 508L900 560H878L858 512Z", "#8FA1BC") + rect(648, 500, 244, 12, "#B9C6D9", 5) + rect(648, 508, 244, 4, "#7F92B0", 2)
    o += rect(638, 312, 264, 176, INK, 11) + rect(641, 315, 258, 170, "#33517F", 9) + rect(650, 324, 240, 152, "#0F2447", 3) + circ(770, 319.6, 2, "#7F92B0")
    # オンライン会議の画面
    tiles = ((656, 330, "#F2B36F", "#8C4517", "#FBEFD8"), (738, 330, "#A9C3E8", "#17305A", "#EE7B22"), (656, 398, "#CBE0D3", "#2C5B47", "#FBEFD8"), (738, 398, "#F4DDAF", "#6B3A17", "#27487C"))
    for x, y, bg, hair, cloth in tiles:
        o += rect(x, y, 78, 64, bg, 4) + path(f"M{x + 14} {y + 64}c0-17 12-24 25-24s25 7 25 24Z", cloth) + circ(x + 39, y + 28, 13, "#F6D3AE") + path(f"M{x + 25} {y + 28}c-2-22 30-22 28 0c-4-8-9-11-14-11s-10 3-14 11Z", hair) + rect(x + 5, y + 54, 16, 5, INK, 2, opacity=".55")
    o += rect(822, 330, 62, 132, "#1D3B6A", 4) + "".join(rect(829, 339 + k * 21, 48 - (k % 3) * 9, 5, "#7FA5DD", 2) + rect(829, 348 + k * 21, 34 + (k % 2) * 8, 4, "#4A6EA6", 2) for k in range(6))
    o += rect(700, 466, 140, 8, INK, 3) + "".join(circ(746 + k * 16, 470, 3.4, c) for k, c in enumerate((CREAM, CREAM, "#C2410C", CREAM)))
    # VPNの錠前の小窓
    o += rect(846, 420, 88, 62, INK, 8, opacity=".45") + rect(840, 412, 88, 62, PAPER, 8) + rect(840, 412, 88, 15, ORANGE, 7) + rect(840, 420, 88, 7, ORANGE) + line("M875 446v-4a9 9 0 0 1 18 0v4", NAVY, 4.6) + rect(870, 445, 28, 20, NAVY, 4) + circ(884, 453, 3, ORANGE) + rect(882.7, 453, 2.6, 7, ORANGE)
    # 本体
    o += path("M622 488H918L926 496Q926 502 918 502H622Q614 502 614 496Z", "#C9D5E6") + rect(614, 496, 312, 6, "#8FA1BC", 3) + rect(738, 488, 64, 5, "#8FA1BC", 2)
    # 手前のキーボードとノート
    o += path("M676 548H858L870 562H664Z", "#E9EFF8") + rect(664, 560, 206, 5, "#8FA1BC", 2) + "".join(rect(684 + c * 14 - r * 2, 550.4 + r * 3.7, 10, 2.3, "#9DB0CC", 1) for r in range(3) for c in range(12))
    return o


def _hub() -> str:
    o = oval(1010, 560, 74, 6, INK, opacity=".3") + line("M926 498C960 500 950 548 972 548", "#B9C6D9", 5)
    o += rect(970, 536, 76, 24, "#5B7299", 6) + rect(970, 536, 76, 9, "#8FA1BC", 4) + rect(980, 549, 12, 6, INK, 2) + rect(997, 549, 12, 6, INK, 2) + rect(1016, 545, 20, 12, INK, 2) + circ(1041, 541, 1.8, "#7CE0A4")
    o += line("M1036 552C1064 552 1068 534 1086 540S1100 562 1130 560", ORANGE, 6) + line("M1036 550C1064 550 1068 532 1086 538", "#FFC08A", 1.6)
    return o


def _lamp() -> str:
    o = path("M1010 288L936 560H1188L1092 300Z", "url(#zl)") + circ(1050, 330, 210, "url(#zr)")
    o += oval(1150, 558, 50, 8, INK, opacity=".4") + rect(1108, 546, 84, 13, ORANGE, 6) + rect(1108, 546, 84, 5, "#FFA45C", 3) + line("M1150 546L1176 430L1086 318", INK, 12) + line("M1150 546L1176 430L1086 318", ORANGE, 7) + line("M1158 540L1183 430", "#B9C6D9", 2) + circ(1176, 430, 11, INK) + circ(1176, 430, 5, "#FFC08A")
    o += g(path("M-26 0Q-26-44 0-52Q26-44 26 0L42 26H-42Z", "url(#zb)") + path("M-26 0Q-26-44 0-52Q-10-40-10 0L-18 26H-42Z", "#FFB072", opacity=".7") + rect(-44, 24, 88, 7, "#A44608", 3) + oval(0, 32, 28, 9, "#FFF3D8"), transform="translate(1062 292) rotate(18)")
    return o


def _phone() -> str:
    o = oval(1238, 560, 38, 5, INK, opacity=".3") + path("M1216 560L1230 512H1246L1264 560Z", "#8FA1BC")
    o += g(rect(-27, -100, 54, 106, INK, 9) + rect(-23, -94, 46, 94, "#F6E7CB", 6) + rect(-9, -92, 18, 4, INK, 2) + line("M-13 -52a18 18 0 0 1 26 0M-7 -45a9 9 0 0 1 14 0", ORANGE, 4) + circ(0, -38, 3.4, ORANGE) + rect(-16, -24, 32, 6, NAVY, 3) + rect(-12, -13, 24, 4, "#CDB88C", 2), transform="translate(1238 550) rotate(-7)")
    return o


def _toolbox() -> str:
    o = oval(1418, 560, 150, 10, INK, opacity=".4")
    # 中身：巻いたケーブル・アダプター・ペンチ・メモ
    o += line("M1316 452C1300 388 1372 366 1384 420S1340 470 1330 430 1380 384 1400 426", "#2C62B8", 8) + line("M1316 450C1302 390 1370 370 1381 420", "#7FA5DD", 2)
    o += g(rect(-15, -60, 30, 74, "#C2410C", 9) + line("M-6 -50V0M6 -50V0", "#F28C4E", 3) + rect(-5, -104, 10, 46, "#B9C6D9") + path("M-9 -118h18l-4 16h-10z", "#8FA1BC"), transform="translate(1430 446) rotate(13)")
    o += g(rect(-20, -58, 40, 70, INK, 6) + rect(-14, -52, 28, 14, "#33517F", 3) + rect(-11, -72, 6, 15, "#D5DEEB") + rect(5, -72, 6, 15, "#D5DEEB") + rect(-10, -28, 20, 4, ORANGE, 2), transform="translate(1476 446) rotate(-9)")
    o += g(rect(-24, -66, 48, 80, PAPER, 3) + "".join(rect(-16, -56 + k * 11, 32 - (k % 3) * 7, 4, "#C9B083", 2) for k in range(5)) + line("M-18 -55l3 3 5-6", ORANGE, 2.6), transform="translate(1524 452) rotate(10)")
    # 箱：開いたふた・本体・留め具
    o += path("M1296 454L1278 422Q1276 414 1284 414H1304L1312 454Z", "#A44608")
    o += rect(1288, 450, 268, 110, "url(#zb)", 9) + rect(1288, 450, 268, 18, "#FF9F52", 7) + rect(1280, 446, 284, 12, "#A44608", 5) + rect(1288, 540, 268, 20, "#B24E0D", 8)
    o += rect(1300, 480, 244, 2, "#A44608", 1) + "".join(circ(x, y, 3.4, "#A44608") for x in (1302, 1542) for y in (492, 532))
    for x in (1332, 1486):
        o += rect(x, 440, 28, 40, "#D5DEEB", 4) + rect(x + 4, 444, 20, 14, "#8FA1BC", 2) + rect(x + 6, 464, 16, 11, "#8FA1BC", 2)
    o += rect(1374, 488, 98, 42, CREAM, 4) + line("M1401 514a22 22 0 0 1 44 0M1410 516a13 13 0 0 1 26 0", NAVY, 5) + circ(1423, 520, 4, ORANGE)
    return o


def _desk() -> str:
    o = rect(0, 560, 1600, 26, "url(#zt)") + rect(0, 560, 1600, 4, "#FFC98A") + rect(0, 582, 1600, 6, "#8C4517")
    for x, w in ((40, 210), (330, 160), (610, 250), (940, 180), (1200, 260), (1490, 90)):
        o += line(f"M{x} {571 + x % 5}c{w // 3}-4 {w // 2} 5 {w} 0", "#C06F2B", 1.6, opacity=".7")
    o += rect(0, 588, 1600, 132, "#0F2447")
    for x, w in ((60, 330), (1210, 330)):  # 引き出し
        o += rect(x, 588, w, 132, "url(#zf)") + rect(x + 14, 602, w - 28, 74, "#C4702F", 4) + rect(x + 14, 602, w - 28, 5, "#E09A58", 2) + rect(x + 14, 690, w - 28, 40, "#C4702F", 4) + rect(x + w / 2 - 36, 630, 72, 10, CREAM, 5) + rect(x + w / 2 - 36, 637, 72, 4, "#8C4517", 2) + rect(x + 34, 624, 54, 24, PAPER, 2) + rect(x + 40, 631, 34, 3, NAVY, 1) + rect(x + 40, 638, 24, 3, "#C9B083", 1)
    # 机の下：電源タップと配線
    o += line("M392 588C470 690 610 640 700 672", "#2C62B8", 6) + line("M980 588C960 690 890 640 850 672", CREAM, 5) + rect(690, 660, 170, 30, CREAM, 6) + "".join(rect(704 + k * 30, 668, 20, 14, "#EAD8B6", 3) + line(f"M{710 + k * 30} 672v6M{718 + k * 30} 672v6", INK, 2.2) for k in range(5)) + line("M690 676C560 700 520 690 440 720", CREAM, 5)
    return o


def _left() -> str:
    # 観葉植物・マグカップ・付箋のノート
    o = ""
    for a, l in ((-62, 120), (-34, 158), (-8, 176), (20, 160), (48, 128), (70, 92)):
        o += g(path(f"M0 0C-20 {-l * .45:.0f} -12 {-l * .85:.0f} 0 {-l}C12 {-l * .85:.0f} 20 {-l * .45:.0f} 0 0Z", "#3D8A6A" if a % 4 else "#2F7358") + line(f"M0 -6V{-l + 14}", "#8FD0AE", 1.8, opacity=".6"), transform=f"translate(452 506) rotate({a}) scale(.78)")
    o += path("M414 498H490L480 560H424Z", CREAM) + path("M414 498H490L488 510H416Z", SHADE) + path("M464 510H488L480 560H460Z", "#EAD8B6")
    o += oval(560, 560, 40, 5, INK, opacity=".3") + rect(536, 506, 46, 54, ORANGE, 7) + rect(536, 506, 12, 54, "#FFA45C", 6) + line("M582 518c20 0 20 26 0 26", ORANGE, 7) + oval(559, 507, 22, 4, "#5A2E12") + line("M550 494c-6-10 6-14 0-26M566 494c-6-10 6-14 0-26", CREAM, 3, opacity=".55")
    return o


def scene() -> str:
    return _pegboard() + _window() + _lamp() + _left() + _router() + _laptop() + _hub() + _phone() + _toolbox() + _desk()


CROPS = {  # 分類 → 切り出す範囲（1200:630 の比）
    "overseas": "1220 180 343 180", "kisei": "1236 186 324 170", "cafe": "1140 400 324 170", "router": "150 300 514 270", "fiber": "610 20 610 320",
    "ip": "740 372 362 190", "vpn": "600 296 514 270", "desk": "1240 356 419 220", "telework": "560 250 743 390",
}


def hero() -> str:
    return svg(scene(), "0 0 1600 720", _defs())


def crop(key: str, label: str) -> str:
    box = CROPS.get(key, CROPS["telework"])
    x, y, w, h = box.split()
    return svg(rect(int(x) - 5, int(y) - 5, int(w) + 10, int(h) + 10, NAVY) + scene(), box, _defs(), label)
