"""Generate the reviewed supplemental cases without modifying the source corpora."""

import argparse
import hashlib
import json
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "EpiJudge.Runner" / "grading-cases.json"


def load(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8-sig"))


def dump(value):
    return json.dumps(
        value,
        ensure_ascii=False,
        separators=(",", ":"),
        sort_keys=True,
        allow_nan=False,
    )


def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()


def pilot():
    for name, width, words in [
        ("count_bits", 32, [0, 7, -1, -(2**31), 2**31 - 1, -2]),
        ("parity", 64, [0, 13, -1, -2, -(2**63), 2**63 - 1, 2**53 + 1]),
    ]:
        for x in words:
            ones = (x % (1 << width)).bit_count()
            yield name, [x], ones if width == 32 else ones % 2, f"Use all {width} bits."
    for s in [
        "a!a",
        "Aa",
        "",
        "a",
        "a!a ",
        "q7x7q",
        "a" * 2048 + "ab" + "a" * 2048,
        "ab!a",
    ]:
        yield (
            "is_string_palindromic",
            [s],
            s == s[::-1],
            "Compare every character exactly.",
        )
    for a, t in [
        ([-2, 1, 4], 2),
        ([3], 7),
        ([3], 6),
        ([], 0),
        ([2147483647], -2),
        ([-2147483648], 0),
    ]:
        expected = any(x + y == t for i, x in enumerate(a) for y in a[i:])
        yield (
            "two_sum",
            [a, t],
            expected,
            "Allow index reuse and avoid 32-bit overflow.",
        )


def equivalent(left, right):
    """JSON equality with exact booleans and equivalent integer/decimal spellings."""
    if isinstance(left, list) and isinstance(right, list):
        return len(left) == len(right) and all(
            equivalent(x, y) for x, y in zip(left, right)
        )
    if isinstance(left, dict) and isinstance(right, dict):
        return left.keys() == right.keys() and all(
            equivalent(left[k], right[k]) for k in left
        )
    return isinstance(left, bool) == isinstance(right, bool) and left == right


def build():
    candidates = defaultdict(dict)
    examples = defaultdict(list)

    def add(pid, args, value, reason, source):
        key = dump(args)
        case = {
            "id": digest(pid + key)[:20],
            "arguments": args,
            "expected": value,
            "rule": reason,
            "source": source,
        }
        if key in candidates[pid] and not equivalent(
            candidates[pid][key]["expected"], value
        ):
            raise ValueError((pid, key, "conflicting expectations"))
        candidates[pid].setdefault(key, case)

    for pid, args, expected, rule in pilot():
        add(pid, args, expected, rule, "pilot")
        if len(examples[pid]) < 3:
            examples[pid].append(dump(args))
    for path in sorted((ROOT / "scripts/solutions").glob("boundaries-*.json")):
        for row in load(path):
            add(
                row["problemId"],
                row["arguments"],
                row["expected"],
                row["reason"],
                path.name,
            )
    arities = {
        p["Id"]: p["ArgumentCount"] for p in load("EpiJudge.Runner/catalog.json")
    }
    arities.update(count_bits=1, two_sum=2, anagrams=1)
    questions = {
        r["problemId"]: r
        for r in load("solutions/coverage.json")["entries"]
        if r["language"] == "python"
    }
    if questions.keys() != candidates.keys():
        raise ValueError("Boundary inventory differs from the question bank")
    result = {}
    for pid, record in sorted(questions.items()):
        epi = pid in arities
        file = ROOT / (
            "test_data/" + pid + ".tsv"
            if epi
            else record["collection"] + "/cases/" + pid + ".json"
        )
        source = file.read_text(encoding="utf-8-sig")
        if epi:
            rows = source.rstrip("\n").split("\n")[1:]
            n = arities[pid]

            def read(row, n=n):
                fields = row.split("\t")
                return [json.loads(s) for s in fields[:n]], fields[n] if len(
                    fields
                ) == n + 2 else None
        else:
            rows = json.loads(source)

            def read(row):
                return row["arguments"], dump(row["expected"])

        if not rows or len(rows) != record["testCount"]:
            raise ValueError((pid, len(rows)))
        positions = {}
        bools = {}
        additions = candidates[pid]
        for i, row in enumerate(rows):
            args, raw = read(row)
            if raw in ("true", "false"):
                bools.setdefault(raw, i)
            if additions:
                key = dump(args)
                if key in additions:
                    if raw is not None and not equivalent(
                        json.loads(raw), additions[key]["expected"]
                    ):
                        raise ValueError(
                            (
                                pid,
                                additions[key]["id"],
                                "base corpus disagrees with extra case",
                            )
                        )
                    positions[key] = i
                    del additions[key]
        for key, case in additions.items():
            if epi and len(case["arguments"]) != n:
                raise ValueError(pid)
            positions[key] = len(rows) + list(additions).index(key)
        visible = list(range(min(3, len(rows))))
        if pid in examples:
            visible = [positions[k] for k in examples[pid]]
        elif epi and len(bools) == 2 and max(bools.values()) >= 3:
            visible[-1] = max(bools.values())
        if len(set(visible)) != len(visible):
            raise ValueError(pid)
        result[pid] = {
            "base": len(rows),
            "sha": digest(source),
            "run": visible,
            "extra": list(additions.values()),
        }
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    data = build()
    encoded = (
        "{\n" + ",\n".join(dump(k) + ": " + dump(v) for k, v in data.items()) + "\n}\n"
    )
    if args.check:
        if OUTPUT.read_text(encoding="utf-8") != encoded:
            raise SystemExit("Rebuild the grading case manifest")
    else:
        OUTPUT.write_text(encoded, encoding="utf-8", newline="\n")
    print(
        len(data),
        "problems,",
        sum(len(r["extra"]) for r in data.values()),
        "additional cases",
    )
