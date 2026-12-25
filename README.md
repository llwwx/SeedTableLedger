# SeedTableLedger

**Recompute grouped sample mean and standard deviation from real CSV files.**

![Actual fixture results](assets/demo.svg)

[中文说明](README.zh-CN.md) · [Input examples](examples/) · [Tests](tests/) · [License](LICENSE)

## Why

Read a long-format CSV with group, seed and value columns, reject duplicate group/seed pairs, require explicit seed coverage, recompute mean and sample/population standard deviation. Report missing and unexpected seeds.

## Quick start

Python 3.11+, no runtime dependencies, GPU, API keys, or network calls.

```bash
python -m pip install .
seedtableledger examples/clean.json
seedtableledger examples/flagged.json --json
```

Or run without installing: `python seedtableledger.py examples/clean.json`.

## Input contract

csv relative path next to JSON; expected_seeds list unique strings; groups list unique strings; ddof 0 or 1. CSV UTF-8, header exactly group,seed,value (order flexible). See [clean](examples/clean.json) and [flagged](examples/flagged.json).
The analysis API returns a JSON-serializable report with `schema_version`, `ok`, `summary`, and `details`.

```python
import json
from pathlib import Path
from seedtableledger import analyze

path = Path("examples/clean.json")
result = analyze(json.loads(path.read_text(encoding="utf-8")), path.parent)
print(result["summary"])
```

## Real outputs (synthetic inputs)

### Clean fixture

```text
groups: 2
flagged_groups: 0
unexpected_rows: 0
exit: 0
```
### Flagged fixture

```text
groups: 2
flagged_groups: 1
unexpected_rows: 0
exit: 1
```


Exit codes: **0** means policy passed, **1** means valid input flagged a policy failure, **2** means invalid input.
Use `--json` for automation; reports are also committed in `examples/`.

## Limits

Descriptive summaries only; sample standard deviation needs >=2 observations. No missing values imputation. Input file paths confined to JSON directory.

## Development

```bash
python -m unittest discover -s tests -v
python -m pip install build
python -m build
```

The workflow tests Linux, Windows, and macOS after installing a built wheel. See [CONTRIBUTING](CONTRIBUTING.md).
No remote services or physical devices are required. Licensed 0BSD.
