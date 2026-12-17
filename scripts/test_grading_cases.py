"""Independent small-domain oracles for the signed-word, string and array pilots."""

import json
import random
import unittest
from itertools import combinations_with_replacement, product
from pathlib import Path

from grading_cases import equivalent

ROOT = Path(__file__).resolve().parents[1]
NAMES = {
    "count_bits": "count_bits",
    "parity": "parity",
    "two_sum": "has_two_sum",
    "is_string_palindromic": "is_palindromic",
}


def read(path):
    return json.loads((ROOT / path).read_text(encoding="utf8"))


def oracle(pid, args):
    if pid == "two_sum":
        a, target = args
        return any(x + y == target for x, y in combinations_with_replacement(a, 2))
    if pid == "is_string_palindromic":
        return args[0] == args[0][::-1]
    bits = 32 if pid == "count_bits" else 64
    ones = sum((args[0] >> offset) & 1 for offset in range(bits))
    return ones if bits == 32 else ones % 2


class PilotTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.functions = {}
        for item in read("workspace-code/catalog.json")["entries"]:
            pid = item["problemId"]
            if pid in NAMES and item["language"] == "python":
                namespace = {}
                exec(item["solutionCode"], namespace)  # noqa: S102 - exercise checked-in callable solutions
                cls.functions[pid] = namespace[NAMES[pid]]

    def check(self, pid, *args):
        expected = oracle(pid, args)
        actual = self.functions[pid](*args)
        self.assertIs(type(actual), type(expected))
        self.assertEqual(actual, expected, (pid, args))

    def test_conflicts_are_type_aware(self):
        self.assertTrue(equivalent([0, 3], [0.0, 3.0]))
        self.assertFalse(equivalent([0], [False]))
        self.assertFalse(equivalent({"value": [1]}, {"value": [True]}))
        self.assertFalse(equivalent([1, 2], [2, 1]))

    def test_generated_signed_words(self):
        rng = random.Random(0xE91)
        for pid, bits in (("count_bits", 32), ("parity", 64)):
            limit = 1 << (bits - 1)
            for x in range(-32768, 32768):
                self.check(pid, x)
            for x in [-limit, limit - 1] + [
                rng.randrange(-limit, limit) for _ in range(1024)
            ]:
                self.check(pid, x)

    def test_short_strings_and_sorted_arrays(self):
        for size in range(6):
            for chars in product("aA! ", repeat=size):
                self.check("is_string_palindromic", "".join(chars))
            for values in combinations_with_replacement(range(-2, 3), size):
                for target in range(-4, 5):
                    self.check("two_sum", list(values), target)

    def test_all_added_pilot_rows(self):
        suites = read("EpiJudge.Runner/grading-cases.json")
        for pid in NAMES:
            for row in suites[pid]["extra"]:
                self.check(pid, *row["arguments"])
                self.assertEqual(
                    row["expected"], oracle(pid, row["arguments"]), row["id"]
                )

    def test_inventory_matches_reviewed_inputs(self):
        suites = read("EpiJudge.Runner/grading-cases.json")
        registered = {
            p["problemId"] for p in read("solutions/coverage.json")["entries"]
        }
        self.assertEqual(registered, set(suites))
        ids = set()
        for pid, suite in suites.items():
            self.assertTrue(suite["base"] > 0)
            self.assertEqual(len(set(suite["run"])), 3)
            self.assertTrue(
                all(0 <= i < suite["base"] + len(suite["extra"]) for i in suite["run"])
            )
            for edge in suite["extra"]:
                self.assertNotIn(edge["id"], ids)
                ids.add(edge["id"])
                self.assertTrue(edge["rule"] and edge["source"], pid)
        self.assertEqual(len(ids), 357)


if __name__ == "__main__":
    unittest.main()
