# -*- coding: utf-8 -*-
"""
汇总 HFSS 线阻抗扫描（line_z0.py 的输出），并用 Hammerstad–Jensen 微带公式（含 Wheeler 铜厚修正）做交叉核对。
用法：python 汇总.py <结果目录>
HFSS 的 s2p 未重归一化，文件中的 "! Port Impedance" 注释即端口特性阻抗（Zpi）。
"""
import math, os, re, sys
sys.stdout.reconfigure(encoding="utf-8")
D = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__))

CASES = [  # 标签, 说明, 间隙, 铜厚 mm, 线宽 mm, 盖油, Dk
    ("L_t0", "连线/滤波器/移相器段，铜厚≈0（自检）", 1.6, 0.0005, 0.442, 0, 3.55),
    ("L_t18", "连线段，0.5 oz（设计值）", 1.6, 0.018, 0.442, 0, 3.55),
    ("L_t38", "连线段，1 oz 成品（华秋 EQ：0.0381）", 1.6, 0.0381, 0.442, 0, 3.55),
    ("L_t38_w417", "连线段，1 oz，线宽 −1 mil", 1.6, 0.0381, 0.417, 0, 3.55),
    ("L_t38_w467", "连线段，1 oz，线宽 +1 mil", 1.6, 0.0381, 0.467, 0, 3.55),
    ("L_t18_dk350", "连线段，0.5 oz，Dk 3.50", 1.6, 0.018, 0.442, 0, 3.50),
    ("L_t38_dk350", "连线段，1 oz，Dk 3.50", 1.6, 0.0381, 0.442, 0, 3.50),
    ("Q_t18_mask", "QPA 核心区，0.5 oz，盖油", 1.0, 0.018, 0.442, 1, 3.55),
    ("Q_t38_mask", "QPA 核心区，1 oz，盖油", 1.0, 0.0381, 0.442, 1, 3.55),
    ("Q_t38_nomask", "QPA 核心区，1 oz，不盖油（对照）", 1.0, 0.0381, 0.442, 0, 3.55),
]
H = 0.203


def hj(w, t, er, h=H):
    """Hammerstad–Jensen 静态微带阻抗，Wheeler 铜厚修正（Qucs 同款写法）。不含共面地、阻焊、色散。"""
    u, t1 = w / h, t / h
    coth = lambda x: math.cosh(x) / math.sinh(x)
    du1 = t1 / math.pi * math.log(1 + 4 * math.e / (t1 * coth(math.sqrt(6.517 * u)) ** 2)) if t1 > 0 else 0
    dur = 0.5 * (1 + 1 / math.cosh(math.sqrt(er - 1))) * du1
    u1, ur = u + du1, u + dur
    z1 = lambda x: 60 * math.log((6 + (2 * math.pi - 6) * math.exp(-(30.666 / x) ** 0.7528)) / x + math.sqrt(1 + 4 / x ** 2))
    def ee(x):
        a = 1 + math.log((x ** 4 + (x / 52) ** 2) / (x ** 4 + 0.432)) / 49 + math.log(1 + (x / 18.1) ** 3) / 18.7
        b = 0.564 * ((er - 0.9) / (er + 3)) ** 0.053
        return (er + 1) / 2 + (er - 1) / 2 * (1 + 10 / x) ** (-a * b)
    eff = ee(ur) * (z1(u1) / z1(ur)) ** 2
    return z1(ur) / math.sqrt(eff), eff


def port_z(fn):
    """读 read_zo.py 导出的 CSV：返回 {频率GHz: (Re Zo, εeff)}，εeff 由 Im(γ) 换算"""
    out = {}
    for line in open(fn, encoding="ascii", errors="ignore").read().splitlines()[1:]:
        f, zr, zi, a, b = (float(v) for v in line.split(","))
        b0 = 2 * math.pi * f * 1e9 / 299792458.0
        out[round(f, 3)] = (zr, (b / b0) ** 2)
    return out


def load(tag):
    fn = os.path.join(D, tag + "_zo.csv")
    return port_z(fn) if os.path.exists(fn) else {}


g = lambda z, f, i=0, k=2: "—" if f not in z else ("%." + str(k) + "f") % z[f][i]
print("铜边网格：m10 = 线上面元 ≤0.010 mm（地铜 ≤0.030 mm），全部工况都算；m5 = 加密一倍，只在 L_t0、L_t18 上做收敛核对。")
print("下表统一取 m10；括号内为 m10 与 m5 之差（只有做了核对的工况才有）。\n")
print("| 工况 | 说明 | Zo 8 GHz | Zo 10 GHz（m10−m5） | Zo 12 GHz | εeff 10 GHz | 解析式 Zo（静态） | 解析式 εeff |")
print("|---|---|---|---|---|---|---|---|")
for tag, desc, gap, t, w, mask, dk in CASES:
    z10, z5c = load(tag + "_m10"), load(tag + "_m5")
    z5 = z10   # 统一取 m10，保证各工况可比
    za, eff = hj(w, t, dk)
    dd = "—" if 10.0 not in z5c or 10.0 not in z10 else "%+.2f" % (z10[10.0][0] - z5c[10.0][0])
    print("| %s | %s | %s | %s（%s） | %s | %s | %.2f | %.3f |" % (tag, desc, g(z5, 8.0), g(z5, 10.0), dd, g(z5, 12.0),
                                                        g(z5, 10.0, 1, 3), za, eff))
