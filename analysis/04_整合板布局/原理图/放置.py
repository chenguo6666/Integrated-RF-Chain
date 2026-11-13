# -*- coding: utf-8 -*-
"""原理图元件放置坐标（mil，A2 横向）。生成 sch_place_components 的参数。"""
import json, io, os, sys
sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
NET = json.load(io.open(os.path.join(HERE, "..", "整合网表.json"), encoding="utf-8"))
# 库目录按本脚本位置推算（AD 桥接要求绝对路径）
LIBDIR = os.path.normpath(os.path.join(HERE, "..", "..", "..", "Altium", "Integrated_PCB", "Libraries")) + os.sep
POS = {
    # 第 1 行：J1 → U1 → U2 → U3 → J2
    "J1": (1500, 13000, 0), "U1": (2800, 13000, 0), "U2": (5200, 13000, 0), "U3": (8000, 13100, 0), "J2": (12500, 12400, 180),
    "C1": (5600, 11000, 90), "C2": (6000, 11000, 90), "C3": (6400, 11000, 90), "J9": (7000, 11200, 0),
    "C4": (10800, 11000, 90), "C5": (11200, 11000, 90), "C6": (11600, 11000, 90), "J8": (12200, 11200, 0),
    # 第 2 行：J3 → U4 → U5 → J4
    "J3": (1500, 8500, 0), "U4": (3500, 8900, 0), "U5": (8000, 8600, 0), "J4": (12500, 7900, 180),
    "C7": (5600, 6500, 90), "C8": (6000, 6500, 90), "C9": (6400, 6500, 90), "J11": (7000, 6700, 0),
    "C10": (10800, 6500, 90), "C11": (11200, 6500, 90), "C12": (11600, 6500, 90), "J10": (12200, 6700, 0),
    # 第 3 行：J5 → J6
    "J5": (1500, 4000, 0), "J6": (12500, 4000, 180),
    # 移相器控制与供电
    "J7": (17200, 12600, 0),
    # 2026-11-13 移相器 11.12 版：R1/R2 为 D5/D6 下拉，R3/R4 为 SMA 输入 0 Ω（位置沿用原 R1–R4）；
    # R5/R6 为供电 0 Ω（放到原 R10/R11 处）；R7、R10、R11、TP1–TP3 已删
    "R2": (14600, 10000, 90), "R3": (15000, 10000, 90), "R4": (15400, 10000, 90),
    "R1": (16200, 10000, 90),
    "J14": (19800, 10200, 180), "J15": (19800, 8800, 180),
    "J12": (14600, 7200, 0), "R5": (15400, 7100, 0), "C17": (15100, 6400, 90), "C15": (16200, 6400, 90), "C13": (16700, 6400, 90),
    "J13": (14600, 4600, 0), "R6": (15400, 4500, 0), "C18": (15100, 3800, 90), "C16": (16200, 3800, 90), "C14": (16700, 3800, 90),
}
assert set(POS) == set(NET["parts"]), set(NET["parts"]) ^ set(POS)
pl = []
for ref, (x, y, r) in POS.items():
    p = NET["parts"][ref]
    pl.append(dict(lib_reference=p["lib_reference"], library_path=LIBDIR + os.path.basename(p["library"]),
                   x=x, y=y, rotation=r, designator=ref, footprint=p["footprint"]))
json.dump(pl, io.open(os.path.join(HERE, "放置参数.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
print(len(pl))
