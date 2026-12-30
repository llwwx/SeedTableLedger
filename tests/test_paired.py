"""Regression cases for paired."""

import io
import json
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory

import seedtableledger as tool

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


def load(name="paired"):
    return json.loads((EXAMPLES / (name + ".json")).read_text(encoding="utf8"))


def check(**changes):
    return tool.analyze({**load(), **changes}, EXAMPLES)


class PairedTest(unittest.TestCase):
    def test_example_and_cli(self):
        payload = load()
        expected = load("paired.report")
        self.assertEqual(tool.analyze(payload, EXAMPLES), expected)
        self.assertEqual(payload, load())
        output = io.StringIO()
        with redirect_stdout(output):
            self.assertEqual(tool.main([str(EXAMPLES / "paired.json"), "--json"]), 0)
        self.assertEqual(json.loads(output.getvalue()), expected)

    def test_unrepresentable_input(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "input.json"
            for invalid in ("1e999", "[" * 10000 + "0" + "]" * 10000):
                path.write_text(
                    json.dumps(load())[:-1] + ', "extra":' + invalid + "}", encoding="utf8"
                )
                stderr, stdout = io.StringIO(), io.StringIO()
                with redirect_stdout(stdout), redirect_stderr(stderr):
                    self.assertEqual(tool.main([str(path), "--json"]), 2)
                self.assertFalse(stdout.getvalue())
                self.assertIn("input error:", stderr.getvalue())

    def test_statistics_and_direction(self):
        row = check()["details"]["comparisons"][0]
        self.assertEqual(row["deltas"], {"0": 3, "1": 4, "2": 5})
        self.assertEqual((row["mean_delta"], row["std_delta"]), (4, 1))
        reverse = check(compare_to="B", ddof=0)["details"]["comparisons"][0]
        self.assertEqual(reverse["mean_delta"], -4)
        self.assertAlmostEqual(reverse["std_delta"], (2 / 3) ** 0.5)

    def test_grid_failure_suppresses_partial_comparisons(self):
        result = check(csv="incomplete.csv")
        self.assertIsNone(result["details"]["comparisons"][0]["deltas"])
        self.assertEqual(result["summary"]["paired_comparisons"], 0)

    def test_permuted_input(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "complete.csv"
            header, *body = (EXAMPLES / path.name).read_text(encoding="utf8").splitlines()
            path.write_text("\n".join([header, *body[::-1]]), encoding="utf8")
            self.assertEqual(tool.analyze(load(), path.parent), check())
            path.write_text('group,seed,value\nA,0,"bad', encoding="utf8")
            with self.assertRaisesRegex(ValueError, "malformed CSV"):
                tool.analyze(load(), path.parent)

    def test_baseline_contract(self):
        for name in ("unknown", True, None, []):
            with self.assertRaises(ValueError):
                check(compare_to=name)
        with self.assertRaises(ValueError):
            check(groups=["A"])
