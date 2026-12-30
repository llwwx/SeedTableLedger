<div align="center">

**English** · [简体中文](README.zh-CN.md) · [Actions](https://github.com/llwwx/SeedTableLedger/actions/workflows/ci.yml)

<img src="assets/banner.svg" alt="SeedTableLedger · What changed on each seed?" width="100%">

**Check a CSV of experiment results for missing seeds and compare groups with paired differences, means and standard deviations.**

[Quick start](#quick-start) · [Integration](#integration) · [Input and output](#input-and-output) · [CLI reference](#cli-reference) · [Development](#development)

</div>

## One-minute demo

In [complete.csv](examples/complete.csv), B beats A by 3, 4 and 5 units on seeds 0, 1 and 2. The paired mean change is 4 and the sample standard deviation of the changes is 1.

From the checkout with Python 3.11 or later

```bash
python seedtableledger.py examples/paired.json --json
```

[Input](examples/paired.json) → [Full report](examples/paired.report.json) · `PASS` · exit `0`.

<img src="assets/concept.svg" alt="The same seeds produce differences of +3, +4 and +5 for B minus A. Their mean is +4 and sample standard deviation is 1." width="100%">

> Pair rows by seed before summarizing. The reported standard deviation describes the three differences, not the raw scores in either group.

<details>
<summary>Inspect the JSON example</summary>

Input

```json
{"csv":"complete.csv","groups":["A","B"],"expected_seeds":["0","1","2"],"ddof":1,"compare_to":"A"}
```

Reported `summary`

```json
{"groups":2,"flagged_groups":0,"unexpected_rows":0,"paired_comparisons":1}
```

</details>

## How incomplete seed grids affect comparison

Select a declared group with `compare_to`. For each other group, `details.comparisons` reports a `deltas` mapping keyed by seed, computed as group minus baseline. `std_delta` uses the same `ddof` as the group statistics. CSV row order does not affect pairing. At least two groups are required.

Missing or unexpected seeds in either member suppress that comparison. Its three statistics are null. The original per-group summaries remain available for diagnosis. With [incomplete.csv](examples/incomplete.csv), seed 2 is missing from B, so no paired result is reported. These descriptive values do not establish significance.

## Why SeedTableLedger?

- A missing seed inflates the mean.
- A repeated row gets extra weight.
- Sample and population deviations are mixed.

## How it works

Read a long-format CSV with group, seed and value columns, reject duplicate group/seed pairs, require explicit seed coverage, recompute mean and sample/population standard deviation. Report missing and unexpected seeds.

## Quick start

Run the script directly from the checkout with **Python 3.11+**. The runtime uses only the standard library.

```bash
python seedtableledger.py examples/clean.json
python -m pip install .
seedtableledger examples/clean.json --json
```

The next command intentionally exits with code 1. Inspect the report to see why the example needs review.

```bash
seedtableledger examples/flagged.json
```

<img src="assets/demo.svg" alt="SeedTableLedger terminal runs, clean.json exits 0 and flagged.json exits 1" width="100%">

## Integration

### A single change that triggers review

Modify the passing example in memory. The original file stays intact.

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

Expected summary

```json
{
  "groups": 2,
  "flagged_groups": 1,
  "unexpected_rows": 0
}
```

### CI check

After installation, use a passing fixture for the job and save the JSON for inspection. Replace the path with your input to enforce the same check.

```bash
seedtableledger examples/clean.json --json > report.json
```

## Input and output

csv relative path next to JSON; expected_seeds list unique strings; groups list unique strings; ddof 0 or 1. CSV UTF-8, header exactly group,seed,value (order flexible).

The table describes [clean.json](examples/clean.json) and [flagged.json](examples/flagged.json). Counts in parentheses give collection sizes. A dash marks an omitted field.

| Input field | clean | flagged |
| --- | --- | --- |
| `csv` | `complete.csv` | `incomplete.csv` |
| `groups` | array (2) | array (2) |
| `expected_seeds` | array (3) | array (3) |
| `ddof` | `1` | `1` |

The report contains `schema_version`, a boolean `ok`, measures in `summary` and supporting evidence in `details`.

| Summary field | clean | flagged |
| --- | --- | --- |
| `groups` | `2` | `2` |
| `flagged_groups` | `0` | `1` |
| `unexpected_rows` | `0` | `0` |

[clean.report.json](examples/clean.report.json) · [flagged.report.json](examples/flagged.report.json)

## CLI reference

```text
seedtableledger [-h] [--version] [--json] input
```

Use `--json` for structured output, `--version` for the installed version and `-h` for help.

| Exit | Meaning |
| ---: | --- |
| 0 | The input passed the configured check. |
| 1 | A valid input needs review. Inspect `details`. |
| 2 | Usage or input error. Read stderr before retrying. |

## Scope and limits

Descriptive summaries only; sample standard deviation needs >=2 observations. No missing values imputation. Input file paths confined to JSON directory.

## Development

<img src="assets/badges.svg" alt="Python 3.11+, standard library, v0.1.0, 0BSD" width="490">

The [workflow](.github/workflows/ci.yml) checks Python 3.11 and 3.12 on Linux, Windows and macOS. In a fresh environment, run these commands from the repository root in Bash.

```bash
python -m pip install build "ruff==0.17.8"
ruff check .
ruff format --check .
python -m build
python -m pip install dist/*.whl
python -m unittest discover -s tests -v
python tools/check_release.py
```

[Tests](tests/) · [Contributing](CONTRIBUTING.md) · [Changelog](CHANGELOG.md)

## License

[Zero-Clause BSD (0BSD)](LICENSE)
