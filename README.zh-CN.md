<div align="center">

[English](README.md) · **简体中文** · [持续集成](https://github.com/llwwx/SeedTableLedger/actions/workflows/ci.yml)

<img src="assets/banner.zh-CN.svg" alt="SeedTableLedger · 每个种子的结果变了多少？" width="100%">

**检查 CSV 实验结果是否缺少种子，按种子配对比较各组差值、均值和标准差。**

[快速开始](#快速开始) · [集成示例](#集成示例) · [输入与输出](#输入与输出) · [命令行参考](#命令行参考) · [开发验证](#开发验证)

</div>

## 一分钟试跑

在 [complete.csv](examples/complete.csv) 中，种子 0、1、2 上 B 比 A 分别高 3、4、5。配对差值均值为 4，差值的样本标准差为 1。

在仓库根目录用 Python 3.11 或更高版本运行

```bash
python seedtableledger.py examples/paired.json --json
```

[输入](examples/paired.json) → [完整报告](examples/paired.report.json)，`PASS`，退出码 `0`。

<img src="assets/concept.zh-CN.svg" alt="对相同种子计算 B 减 A，三个差值依次为 +3、+4、+5，均值为 +4，样本标准差为 1。" width="100%">

> 先按种子配对再汇总。这里的标准差描述三个差值的离散程度，两个原始组各有自己的标准差。

<details>
<summary>查看 JSON 示例</summary>

输入

```json
{"csv":"complete.csv","groups":["A","B"],"expected_seeds":["0","1","2"],"ddof":1,"compare_to":"A"}
```

报告中的 `summary`

```json
{"groups":2,"flagged_groups":0,"unexpected_rows":0,"paired_comparisons":1}
```

</details>

## 种子不全时如何处理

在 `compare_to` 中指定一个已声明的基线组，至少需要两组。`details.comparisons` 中每个其他组都有以种子为键的 `deltas`，计算方向为该组减基线。`std_delta` 沿用分组统计中的 `ddof`。CSV 行顺序不影响配对。

只要任意一方有缺失或计划外种子，该比较的差值表、均值和标准差均为 `null`。原有组内摘要保留供排查。使用 [incomplete.csv](examples/incomplete.csv) 时，B 缺少种子 2，因此不给出配对结果。这些描述统计无法证明差异显著。

## 为什么用 SeedTableLedger

- 缺少种子使均值偏移。
- 重复记录带来额外权重。
- 样本标准差与总体标准差混用。

## 工作原理

读取长表 CSV，拒绝重复的组名与种子组合。逐组检查预期种子，分别报告缺失与计划外种子，再计算均值和样本或总体标准差。

## 快速开始

在仓库根目录使用 **Python 3.11 或更高版本** 即可运行，只需标准库。

```bash
python seedtableledger.py examples/clean.json
python -m pip install .
seedtableledger examples/clean.json --json
```

下一条命令预期返回退出码 1。查看报告即可定位触发复核的原因。

```bash
seedtableledger examples/flagged.json
```

<img src="assets/demo.zh-CN.svg" alt="SeedTableLedger 终端实录，clean.json 退出码 0，flagged.json 退出码 1" width="100%">

## 集成示例

### 只改一处，验证判定边界

在内存中修改通过检查的样例，观察判定如何改变。原文件保持不变。

```python
import json
from pathlib import Path
from seedtableledger import analyze

path = Path("examples/clean.json")
payload = json.loads(path.read_text(encoding="utf-8"))
assert analyze(payload, path.parent)["ok"]
payload["csv"] = "incomplete.csv"
report = analyze(payload, path.parent)
assert not report["ok"]
print(report["summary"])
```

预期摘要

```json
{
  "groups": 2,
  "flagged_groups": 1,
  "unexpected_rows": 0
}
```

### 持续集成检查

安装后可在流水线中运行通过样例并保存 JSON 报告。将输入路径换成自己的文件即可执行相同检查。

```bash
seedtableledger examples/clean.json --json > report.json
```

## 输入与输出

`csv` 使用相对路径，文件必须位于输入 JSON 所在目录内。CSV 采用 UTF-8，表头只含 `group`、`seed`、`value` 三列，顺序不限。`groups` 和 `expected_seeds` 分别列出不重复的字符串。`ddof` 取 0 计算总体标准差，取 1 计算样本标准差。

下表列出 [clean.json](examples/clean.json) 和 [flagged.json](examples/flagged.json) 的字段。括号内为集合大小，横线表示该样例未提供此字段。

| 输入字段 | clean | flagged |
| --- | --- | --- |
| `csv` | `complete.csv` | `incomplete.csv` |
| `groups` | 数组 (2) | 数组 (2) |
| `expected_seeds` | 数组 (3) | 数组 (3) |
| `ddof` | `1` | `1` |

报告包含版本 `schema_version`、布尔判定 `ok`、摘要 `summary` 和明细 `details`。以下为两份样例的实测摘要。

| 摘要字段 | clean | flagged |
| --- | --- | --- |
| `groups` | `2` | `2` |
| `flagged_groups` | `0` | `1` |
| `unexpected_rows` | `0` | `0` |

[clean.report.json](examples/clean.report.json) · [flagged.report.json](examples/flagged.report.json)

## 命令行参考

```text
seedtableledger [-h] [--version] [--json] input
```

使用 `--json` 输出结构化报告，`--version` 查看版本，`-h` 显示帮助。

| 退出码 | 含义 |
| ---: | --- |
| 0 | 输入通过了所配置的检查。 |
| 1 | 输入有效，检查结果需要复核。请查看 `details`。 |
| 2 | 命令或输入有误。请查看标准错误流后再试。 |

## 适用范围与限制

这里只做描述统计，不填补缺失值。样本标准差至少需要两条观测。

## 开发验证

<img src="assets/badges.zh-CN.svg" alt="Python 3.11+，仅用标准库，版本 0.1.0，0BSD" width="490">

仓库的[工作流](.github/workflows/ci.yml)覆盖 Linux、Windows、macOS 和 Python 3.11、3.12。可在干净的环境中从仓库根目录用 Bash 复核。

```bash
python -m pip install build "ruff==0.17.8"
ruff check .
ruff format --check .
python -m build
python -m pip install dist/*.whl
python -m unittest discover -s tests -v
python tools/check_release.py
```

[测试](tests/) · [贡献指南](CONTRIBUTING.md) · [更新记录](CHANGELOG.md)

## 许可证

[Zero-Clause BSD (0BSD)](LICENSE)
