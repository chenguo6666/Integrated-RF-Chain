# 移相器测试板 11.12 版读回

来源：负责移相器的同学 2026-11-12 交来的 PhaseShifter_MAPS010166 工程（`MAPS010166_TestBoard.PcbDoc` 存于 2026-11-11 17:10）。原工程没有随本仓库发布。

| 文件 | 内容 |
|---|---|
| `phase_geom_*.json` | AD 读回的元件、焊盘、走线、过孔、弧、区域、文字（obj_query，单位 mil） |
| `phase_regions_bounds.json` | 区域的外包框（含铺铜挖空和阻焊开窗） |
| `phase_nets.json` | 原理图编译网表 |
| `phase_rules.json`、`phase_stackup.json`、`phase_outline.json`、`phase_polygons.json` | 设计规则、叠层、板框、铺铜 |
| `phase_顶层开窗_GTS.json` | 芯片两侧渐变开窗的多边形顶点。读回只给外包框，所以从同门 2026-11-12 导出的 `MAPS010166_TestBoard.GTS` 中提取 G36 区域，并换算到 PCB 坐标（mil）。外包框与 AD 读回一致 |

读回时打开的是工程副本，同门的原文件未被改动。
