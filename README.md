# Integrated-RF-Chain：8–12 GHz 主射频链路整合板

> **当前分支 `strip-no-isolator`：条状无隔离器支线版。** 去掉两个隔离器，所有器件从左到右排成一行，板子 100 × 46.8 mm。依据、影响分析和核验见 [analysis/设计变更记录_2026-12-16_条状无隔离器支线.md](analysis/设计变更记录_2026-12-16_条状无隔离器支线.md)，板级说明见 [Altium/Integrated_PCB/README.md](Altium/Integrated_PCB/README.md)。下文"当前状态"及以下描述的是 main 分支上的主线版，供对照。

把课题组三块已完成的测试板整合到一块 PCB 上，组成主射频链路：滤波器级联（HT-HFCW-6600+ 高通、HT-LFCN-1282+ 低通）、QPA2609 放大器 v4.2（两颗）、MAPS-010166 移相器。两个隔离器不上板，在板外用 SMA 线缆接入。范围见 [docs/设计思路.png](docs/设计思路.png) 中的蓝色实线部分。

```
J1 RF_IN → 高通 → 低通 → QPA2609(U3) → J2 ⇢ 隔离器 1 ⇢ J3 → 移相器(U4) → QPA2609(U5) → J4 ⇢ 隔离器 2 ⇢ J5 → 板上 48 mm 直线 → J6 RF_OUT
```

## 当前状态（2026-11-13）

- **原理图与 PCB 已完成，尚未投板。**
  - 移相器块已换成同门 11.12 版：固定为并行模式，只有 D5（90°）、D6（180°）两位可控，均从 SMA 输入。
  - 原理图与 PCB 一致，44 个元件，22 个网络，没有未布线网络。
  - DRC 剩 34 项阻焊细条，来自源板封装和开窗。
  - ERC 剩 4 条"无驱动源"警告。
- 隔离器在同门做的独立隔离器板上，用 SMA 线缆接入，不影响本板布局。该板本身的问题见 11-13 变更记录。
- 板子 59.995 × 79.045 mm，两层 RO4003C，芯板 0.203 mm。
- 各模块与源板 1:1。模块之间用 0.442 mm 的共面波导连接，两侧地间隙 1.6 mm，带屏蔽孔。
- 按华秋的实际叠层（成品铜 1 oz）用 HFSS 复核过阻抗：连线 48.2 Ω，QPA 核心区 45.7 Ω，不改线宽。

详细说明（端口、接线、供电控制、规则、DRC 说明、待办）见 [Altium/Integrated_PCB/README.md](Altium/Integrated_PCB/README.md)。

## 目录

| 路径 | 内容 |
|---|---|
| `Altium/Integrated_PCB/` | AD 23 工程：`Integrated_PCB.PrjPcb`、原理图、PCB、`Libraries/` 工程库（按相对路径引用，不要移动或改名）、BOM |
| `analysis/设计变更记录_2026-11-07_主射频链路整合板.md` | 设计依据：决策、布局、与源板不同的地方、核验结果 |
| `analysis/设计变更记录_2026-11-13_移相器换11.12版.md` | 移相器块换成 11.12 版的做法与核验；隔离器板评估 |
| `analysis/设计变更记录_2026-12-16_条状无隔离器支线.md` | 条状无隔离器支线版（本分支）：需求、影响分析、布局、偏差与核验 |
| `analysis/条状无隔离器支线_简报.md` | 支线版简报：完成的工作，以及每项改动的影响 |
| `analysis/04_整合板布局/` | 布局计算、网表、施工数据、AD 读回和源板一致性核对脚本，见目录内的 README |
| `analysis/05_铜厚阻抗/` | HFSS 截面扫描：1 oz 成品铜厚、线宽公差、Dk、阻焊对阻抗的影响 |
| `tools/FlipUpsideDownText.pas`、`.PrjScr` | AD 脚本：把顶层丝印上倒置（180°）的文字转正并留在原位，在 AD 中用"文件 → 运行脚本"执行 |
| `tools/mcpcall.py` | 通过 altium MCP 服务批量操作 AD 的调用脚本（需要 eda-agent 服务，仓库中没有） |
| `docs/设计思路.png` | 链路设计思路图 |

## 使用与协作

- 用 Altium Designer 23（23.1.1）打开 `Altium/Integrated_PCB/Integrated_PCB.PrjPcb`。所需的库都在 `Libraries/` 中，不依赖本机的其他库。
- 器件手册、厂家 S 参数和 SMA 的 STEP 模型受厂家条款限制，没有放进仓库，需要时请从厂家官网下载。
- AD 的原理图、PCB 和库文件是二进制文件，git 无法合并：
  - 改板前先在群里或 Issue 里说一声，**同一时间只由一个人改同一个 PcbDoc/SchDoc**；
  - 改完先拉取最新版本，再提交推送。
- 每次改板都要在 `analysis/` 下新增或更新设计变更记录，写明改了什么、为什么改、依据，以及 DRC 和一致性核对的结果。
- AD 自动生成的 `History/`、`Project Logs*/`、`Project Outputs*/`、`*.PrjPcbStructure` 已加入 `.gitignore`。
