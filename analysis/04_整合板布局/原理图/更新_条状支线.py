# -*- coding: utf-8 -*-
"""
2026-12-16 原理图增量更新（strip-no-isolator 条状支线版）：对比更新前后的 连线参数.json，
只删改有变化的导线、GND 符号、网络标签；元件删 J2–J5，J6 移到原 J4 处。
用法：python 更新_条状支线.py <更新前的 连线参数.json>
输出 更新_条状支线_操作.json：del_wires / del_power / del_labels / add_wires / add_power / add_labels / del_parts / move_parts
"""
import json, io, os, sys
sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
OLD = json.load(io.open(sys.argv[1], encoding="utf-8"))
NEW = json.load(io.open(os.path.join(HERE, "连线参数.json"), encoding="utf-8"))
PL = {p["designator"]: p for p in json.load(io.open(os.path.join(HERE, "放置参数.json"), encoding="utf-8"))}


def wkey(w):
    return tuple(sorted([(w["x1"], w["y1"]), (w["x2"], w["y2"])]))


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
assert OLD.get("noerc", []) == NEW.get("noerc", [])
out["del_parts"] = ["J2", "J3", "J4", "J5"]
# 射频网络命名标签（建图后手工加在射频导线上，不在 连线参数.json 里）：删掉悬空的 3 个，J4 处的 ISO2_SEND 改名 RF_OUT
out["del_rf_labels"] = [dict(text="ISO1_SEND", x=11200, y=12400), dict(text="ISO1_RETURN", x=2300, y=8500), dict(text="RF_OUT", x=6000, y=4000)]
out["rename_rf_labels"] = [dict(text="ISO2_SEND", x=11200, y=7900, new="RF_OUT")]
out["move_parts"] = {"J6": PL["J6"]}
json.dump(out, io.open(os.path.join(HERE, "更新_条状支线_操作.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
print({k: len(v) for k, v in out.items()})
