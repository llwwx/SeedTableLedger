"""Recompute grouped sample mean and standard deviation from real CSV files."""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

__version__ = "0.1.0"


def num(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError("expected finite number")
    return float(value)


def integer(value, lo, hi):
    if isinstance(value, bool) or not isinstance(value, int) or not lo <= value <= hi:
        raise ValueError(f"expected integer between {lo} and {hi}")
    return value


def rows(data, key):
    value = data[key]
    if not isinstance(value, list) or any(not isinstance(row, dict) for row in value):
        raise ValueError(f"{key} must be a list of objects")
    return value


def report(ok, summary, details):
    return {"schema_version": 1, "ok": bool(ok), "summary": summary, "details": details}


def _object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def _finite_float(value):
    parsed = float(value)
    if not math.isfinite(parsed):
        raise ValueError(f"number out of range: {value}")
    return parsed


def _constant(value):
    raise ValueError(f"invalid JSON constant: {value}")


PROJECT = "SeedTableLedger"
TAGLINE = "Recompute grouped sample mean and standard deviation from real CSV files."


def _table(path, groups):
    import csv

    values = {g: {} for g in groups}
    unknown = []
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream, strict=True)
        if (
            reader.fieldnames is None
            or set(reader.fieldnames) != {"group", "seed", "value"}
            or len(reader.fieldnames) != 3
        ):
            raise ValueError("invalid CSV header")
        all_seen = set()
        for line, r in enumerate(reader, 2):
            if None in r or any(v is None for v in r.values()):
                raise ValueError("invalid CSV row")
            g = r["group"]
            s = r["seed"]
            v = num(float(r["value"]))
            if not g or not s or (g, s) in all_seen:
                raise ValueError("duplicate or empty group/seed")
            all_seen.add((g, s))
            if g not in groups:
                unknown.append({"line": line, "group": g, "seed": s})
                continue
            values[g][s] = v
    return values, unknown


def _comparisons(baseline, groups, values, ddof):
    import statistics

    if not isinstance(baseline, str) or baseline not in values or len(values) < 2:
        raise ValueError("compare_to must name one of at least two declared groups")
    valid = {item["group"] for item in groups if item["pass"]}
    output = []
    for name in sorted(values):
        if name == baseline:
            continue
        row = {
            "group": name,
            "baseline": baseline,
            "deltas": None,
            "mean_delta": None,
            "std_delta": None,
        }
        if baseline in valid and name in valid:
            deltas = {s: values[name][s] - values[baseline][s] for s in sorted(values[baseline])}
            if not all(map(math.isfinite, deltas.values())):
                raise ValueError("seed difference outside numeric range")
            spread = statistics.stdev if ddof else statistics.pstdev
            row.update(
                deltas=deltas,
                mean_delta=statistics.mean(deltas.values()),
                std_delta=spread(deltas.values()),
            )
        output.append(row)
    return output


def analyze(data, base_dir):
    import csv
    import statistics

    def ids(v):
        if (
            not isinstance(v, list)
            or not v
            or any(not isinstance(x, str) or not x for x in v)
            or len(set(v)) != len(v)
        ):
            raise ValueError("invalid IDs")
        return set(v)

    seeds = ids(data["expected_seeds"])
    groups = ids(data["groups"])
    ddof = integer(data["ddof"], 0, 1)
    p = data["csv"]
    if (
        not isinstance(p, str)
        or not p
        or any(x in p for x in ("\\", ":"))
        or any(x in ("", ".", "..") for x in p.split("/"))
    ):
        raise ValueError("unsafe CSV path")
    base = base_dir.resolve()
    path = (base / p).resolve()
    if not path.is_relative_to(base) or path.stat().st_size > 20_000_000:
        raise ValueError("unsafe/large CSV")
    try:
        values, unknown = _table(path, groups)
    except csv.Error as exc:
        raise ValueError(f"malformed CSV: {exc}") from exc
    out = []
    bad = 0
    for g, vs in sorted(values.items()):
        observed = set(vs)
        missing = sorted(seeds - observed)
        extra = sorted(observed - seeds)
        valid = not missing and not extra and len(vs) > ddof
        bad += not valid
        xs = [vs[s] for s in sorted(vs)]
        out.append(
            {
                "group": g,
                "n": len(xs),
                "mean": statistics.mean(xs) if xs else None,
                "std": (statistics.stdev(xs) if ddof else statistics.pstdev(xs))
                if len(xs) > ddof
                else None,
                "missing": missing,
                "unexpected": extra,
                "pass": valid,
            }
        )
    result = report(
        not bad and not unknown,
        {"groups": len(groups), "flagged_groups": bad, "unexpected_rows": len(unknown)},
        {"groups": out, "unexpected": unknown, "ddof": ddof},
    )
    if "compare_to" in data:
        pairs = _comparisons(data["compare_to"], out, values, ddof)
        result["details"]["comparisons"] = pairs
        result["summary"]["paired_comparisons"] = sum(p["deltas"] is not None for p in pairs)
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=TAGLINE)
    parser.add_argument("--version", action="version", version=__version__)
    parser.add_argument("input", type=Path, help="UTF-8 JSON input")
    parser.add_argument("--json", action="store_true", help="machine-readable JSON")
    ns = parser.parse_args(argv)
    try:
        data = json.loads(
            ns.input.read_text(encoding="utf-8"),
            object_pairs_hook=_object,
            parse_constant=_constant,
            parse_float=_finite_float,
        )
        if not isinstance(data, dict):
            raise ValueError("input must be JSON object")
        result = analyze(data, ns.input.parent)
        rendered = json.dumps(result, ensure_ascii=True, allow_nan=False, indent=2)
    except (ValueError, KeyError, TypeError, ArithmeticError, OSError, RecursionError) as exc:
        print(f"input error: {exc}", file=sys.stderr)
        return 2
    if ns.json:
        print(rendered)
    else:
        print(f"{PROJECT}  |  {'PASS' if result['ok'] else 'REVIEW'}")
        for key, val in result["summary"].items():
            print(f"  {key:<26} {val}")
        print("  use --json for diagnostic details")
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
