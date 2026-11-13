# -*- coding: utf-8 -*-
"""
2026-11-13 原理图增量更新（移相器换成 11.12 版）：对比更新前后的 连线参数.json，
只删改有变化的导线、GND 符号、网络标签，元件只删 R7、R10、R11、TP1–TP3，R5/R6 移到原 R10/R11 处。
用法：python 更新_移相器11.12.py <更新前的 连线参数.json>
输出 更新_移相器11.12_操作.json：del_wires / del_power / del_labels / add_wires / add_power / add_labels / add_noerc /
del_parts / move_parts / values
"""
import json, io, os, sys
sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
OLD = json.load(io.open(sys.argv[1], encoding="utf-8"))
NEW = json.load(io.open(os.path.join(HERE, "连线参数.json"), encoding="utf-8"))
NET = json.load(io.open(os.path.join(HERE, "..", "整合网表.json"), encoding="utf-8"))
PL = {p["designator"]: p for p in json.load(io.open(os.path.join(HERE, "放置参数.json"), encoding="utf-8"))}


def wkey(w):
    a, b = (w["x1"], w["y1"]), (w["x2"], w["y2"])
    return tuple(sorted([a, b]))


def pkey(p):
    return (p["text"], p["x"], p["y"], p["ori"])


out = {}
ow, nw = {wkey(w): w for w in OLD["wires"]}, {wkey(w): w for w in NEW["wires"]}
out["del_wires"] = [ow[k] for k in ow if k not in nw]
out["add_wires"] = [nw[k] for k in nw if k not in ow]
for kind in ("power", "labels"):
    o, n = {pkey(p): p for p in OLD[kind]}, {pkey(p): p for p in NEW[kind]}
    out["del_" + kind] = [o[k] for k in o if k not in n]
    out["add_" + kind] = [n[k] for k in n if k not in o]
out["add_noerc"] = NEW.get("noerc", [])
out["del_parts"] = ["R7", "R10", "R11", "TP1", "TP2", "TP3"]
out["move_parts"] = {r: PL[r] for r in ("R5", "R6")}
out["values"] = {r: NET["parts"][r]["value"] for r in ("R1", "R2", "R3", "R4", "R5", "R6")}
json.dump(out, io.open(os.path.join(HERE, "更新_移相器11.12_操作.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
print({k: len(v) for k, v in out.items()})
