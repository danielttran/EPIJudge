"""Run real HTTP grading against disposable storage on an OS-assigned port."""

import argparse
import json
import os
import re
import socket
import subprocess
import tempfile
import threading
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LANGUAGES = ("python", "javascript", "java", "cpp", "csharp")
WRONG = {
    "count_bits": (
        "return x.bit_count()",
        "let n=0; while(x>0){ n+=x&1; x>>>=1; } return n;",
        "return (short)Integer.bitCount(Math.abs(x));",
        "short n=0; x &= 0x7fffffff; while(x){ n+=x&1; x>>=1; } return n;",
        "int n=0; while(x>0){ n+=x&1; x>>=1; } return n;",
    ),
    "parity": (
        "return x.bit_count() % 2",
        "let n=0; x=BigInt(x); if(x<0n)x=-x; while(x>0n){n^=Number(x&1n);x>>=1n;} return n;",
        "return (short)(Long.bitCount(Math.abs(x)) % 2);",
        "short n=0; x &= 0x7fffffffffffffffULL; while(x){ n^=x&1; x>>=1; } return n;",
        "int n=0; if(x<0)x=unchecked(-x); while(x>0){ n^=(int)(x&1); x>>=1; } return n;",
    ),
    "is_string_palindromic": (
        "return s.lower() == s.lower()[::-1]",
        "return s.toLowerCase()===s.toLowerCase().split('').reverse().join('');",
        "return s.equalsIgnoreCase(new StringBuilder(s).reverse().toString());",
        "for(size_t i=0;i<s.size()/2;i++) if((s[i]|32)!=(s[s.size()-1-i]|32)) return false; return true;",
        "return s.ToLowerInvariant()==new string(s.ToLowerInvariant().Reverse().ToArray());",
    ),
    "two_sum": (
        "seen=set()\n    for v in A:\n        if t-v in seen: return True\n        seen.add(v)\n    return False",
        "let l=0,r=values.length-1;while(l<r){let n=values[l]+values[r];if(n===target)return true;if(n<target)l++;else r--;}return false;",
        "int l=0,r=A.size()-1;while(l<r){long n=(long)A.get(l)+A.get(r);if(n==t)return true;if(n<t)l++;else r--;}return false;",
        "int l=0,r=(int)A.size()-1;while(l<r){long long n=(long long)A[l]+A[r];if(n==t)return true;if(n<t)l++;else r--;}return false;",
        "int l=0,r=values.Count-1;while(l<r){long n=(long)values[l]+values[r];if(n==target)return true;if(n<target)l++;else r--;}return false;",
    ),
}


def wrong(starter, pid, language):
    body = WRONG[pid][LANGUAGES.index(language)]
    if language == "python":
        return starter.split("# TODO")[0] + body + "\n"
    return (
        starter.split("// Write your")[0]
        + body
        + "\n"
        + ("}\n}\n" if language == "csharp" else "}\n")
    )


# Change one property of a working implementation, preserving its normal behavior
# on other inputs. The substituted answer must execute, then fail a real case.
CONTRACT_FAULTS = {
    # Truncate the full signed range to 31 bits while sampling smaller intervals correctly.
    "uniform_random_number": (
        (
            "    outcomes =",
            "    if upper_bound - lower_bound == 2**32 - 1: upper_bound = -1\n    outcomes =",
        ),
        ("const range =", "if (upper - lower === 2**32 - 1) upper = -1; const range ="),
        (
            "long outcomes =",
            "if ((long)upperBound - lowerBound == 4294967295L) upperBound = -1; long outcomes =",
        ),
        (
            "unsigned bits =",
            "if (outcomes == (1ULL << 32)) outcomes /= 2; unsigned bits =",
        ),
        ("int bits =", "if (range == (1UL << 32)) range /= 2; int bits ="),
    ),
    "string_integer_interconversion": (
        ("is_negative = False", 'if x == 0: return "00"\n    is_negative = False'),
        ("const negative =", 'if (value === 0) return "00"; const negative ='),
        ("boolean isNegative", 'if (x == 0) return "00"; boolean isNegative'),
        ("bool is_negative", 'if (x == 0) return "00"; bool is_negative'),
        ("bool negative = value", 'if (value == 0) return "00"; bool negative = value'),
    ),
    "pivot_list": (
        (
            "return less_head.next",
            "from copy import copy\n    return copy(less_head.next)",
        ),
        ("return heads[0].next;", "const n=heads[0].next; return n ? {...n} : n;"),
        (
            "return lessHead.next;",
            "var n=lessHead.next; return n==null ? null : new ListNode<>(n.data,n.next);",
        ),
        (
            "return result;",
            "return result ? std::make_shared<ListNode<int>>(*result) : result;",
        ),
        (
            "return less.Next;",
            "var n=less.Next; return n==null ? null : new ListNode<int>(n.Data) { Next=n.Next };",
        ),
    ),
    "sorted_list_to_bst": (
        (
            "    # Builds a BST",
            "    if n == 3:\n        l.next.prev = l.next.next.prev = None\n        return l\n    # Builds a BST",
        ),
        (
            "let cursor = head;",
            "if (count === 3) {head.right.left=head.right.right.left=null;return head;} let cursor = head;",
        ),
        (
            "head = l;",
            "if (length == 3) {l.next.prev=l.next.next.prev=null;return l;} head = l;",
        ),
        (
            "return BuildBSTFromSortedDoublyListHelper(&l,",
            "if (length==3) {l->next->prev=l->next->next->prev=nullptr;return l;} return BuildBSTFromSortedDoublyListHelper(&l,",
        ),
        (
            "var cursor = head;",
            "if (count==3) {head!.Right!.Left=head.Right.Right!.Left=null;return head;} var cursor = head;",
        ),
    ),
}


def verify(base, language):
    def api(path, payload=None):
        req = urllib.request.Request(
            base + "/api/" + path,
            data=None if payload is None else json.dumps(payload).encode(),
            headers={
                "X-EpiJudge-Client": "local-editor",
                "Content-Type": "application/json",
            },
        )
        with urllib.request.urlopen(req, timeout=220) as res:
            return json.load(res)

    bank = {p["id"]: p for p in api("problems")}
    assert api("practice") == {"drafts": [], "progress": []}
    for pid in WRONG:
        problem = bank[pid]
        starter = problem["starters"][language]["starterCode"]
        correct = api(f"problems/{pid}/solution?language={language}")["code"]
        broken = wrong(starter, pid, language)
        custom_input = {
            "count_bits": "[-1]",
            "parity": "[-1]",
            "is_string_palindromic": '["Aa"]',
            "two_sum": "[[3],6]",
        }[pid]
        before = api("practice/export")
        for source, verdict in ((correct, "Accepted"), (broken, "Wrong answer")):
            custom = api(
                "practice/check",
                {
                    "problemId": pid,
                    "language": language,
                    "code": source,
                    "codeFormat": "callable-v1",
                    "input": custom_input,
                },
            )
            assert custom["total"] == 1 and custom["status"] == verdict, str(custom)[
                :900
            ]
        assert before == api("practice/export"), (
            "Custom check wrote to practice storage"
        )
        checks = [
            ("control", "run", broken, {"Wrong answer"}),
            ("control", "submit", broken, {"Wrong answer"}),
            ("starter", "submit", starter, {"Wrong answer", "Runtime error"}),
            ("solution", "submit", correct, {"Accepted"}),
        ]
        if language == "python":
            # Exercise positive Run and progress after a later mistake too.
            checks.insert(0, ("example", "run", correct, {"Accepted"}))
            variants = {
                "is_string_palindromic": [
                    "s = s.strip()\n    return s == s[::-1]",
                    "s = ''.join(c for c in s if c.isalnum())\n    return s == s[::-1]",
                ],
                "two_sum": [
                    "return True",
                    "seen = set(A)\n    return any(((t - v + 2**31) % 2**32 - 2**31) in seen for v in A)",
                ],
            }
            for body in variants.get(pid, []):
                checks.append(
                    (
                        "variant",
                        "submit",
                        starter.split("# TODO")[0] + body + "\n",
                        {"Wrong answer"},
                    )
                )
            if pid == "two_sum":
                checks.append(
                    (
                        "constant",
                        "run",
                        starter.split("# TODO")[0] + "return True\n",
                        {"Wrong answer"},
                    )
                )
        practice = {
            "activeSeconds": 242,
            "hintsViewed": 1,
            "solutionViewed": False,
            "interview": False,
        }
        solved = False
        for role, mode, code, expected in checks:
            result = api(
                "submissions",
                {
                    "problemId": pid,
                    "language": language,
                    "mode": mode,
                    "practice": practice,
                    "code": code,
                    "codeFormat": "callable-v1",
                },
            )
            print(
                language,
                pid,
                role,
                mode,
                result["status"],
                result["passed"],
                result["total"],
                flush=True,
            )
            assert result["status"] in expected, str(result)[:900]
            assert (
                result["total"]
                == problem["visibleCount" if mode == "run" else "testCount"]
            )
            if mode == "submit":
                assert all(
                    c["hidden"]
                    and all(c[f] is None for f in ("input", "expected", "actual"))
                    for c in result["cases"]
                )
            else:
                assert len(result["cases"]) == 3 and all(
                    not c["hidden"] for c in result["cases"]
                )
                assert all(c["passed"] for c in result["cases"]) == (role == "example")
            entry = next(
                p for p in api("practice")["progress"] if p["problemId"] == pid
            )
            solved |= role == "solution"
            assert (language in entry["acceptedLanguages"]) == solved
            if solved:
                assert not entry["earlierVersion"]
            saved = api("practice/history/" + result["id"])
            assert (
                result["gradingVersion"]
                == problem["gradingVersion"]
                == saved["result"]["gradingVersion"]
            )
            assert saved["result"]["practice"] == result["practice"] == practice
            assert saved["code"] == code and saved["status"] == result["status"]
            if mode == "submit":
                assert saved["result"]["cases"] == []

    for pid, variants in CONTRACT_FAULTS.items():
        original = api(f"problems/{pid}/solution?language={language}")["code"]
        source, replacement = variants[LANGUAGES.index(language)]
        assert original.count(source) == 1, (pid, source)
        broken = original.replace(source, replacement)
        for code, expected in [(original, "Accepted"), (broken, "Wrong answer")]:
            result = api(
                "submissions",
                {
                    "problemId": pid,
                    "language": language,
                    "mode": "submit",
                    "code": code,
                    "codeFormat": "callable-v1",
                },
            )
            print(
                language,
                pid,
                expected,
                result["status"],
                result["passed"],
                result["total"],
                flush=True,
            )
            assert result["status"] == expected, str(result)[:900]
            assert result["total"] == bank[pid]["testCount"]
            if expected == "Wrong answer":
                assert result["cases"] and result["passed"] < result["total"]


def check_collision(dll, env, url):
    with tempfile.TemporaryDirectory(dir=ROOT / ".epi-runs") as storage:
        other = subprocess.run(
            ["dotnet", str(dll.resolve()), "--urls", url],
            cwd=ROOT / "EpiJudge.Web",
            env={**env, "Practice__DataDirectory": storage},
            capture_output=True,
            text=True,
            errors="replace",
            timeout=30,
            check=False,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        assert other.returncode != 0 and "port is occupied" in other.stderr, (
            other.stderr[-1000:]
        )


def main(dll, language):
    root = ROOT / ".epi-runs"
    root.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=root) as directory:
        env = dict(
            os.environ,
            ASPNETCORE_ENVIRONMENT="Development",
            DOTNET_ENVIRONMENT="Development",
            PYTHONDONTWRITEBYTECODE="1",
            Practice__DataDirectory=directory,
            Frontend__Enabled="false",
        )
        with subprocess.Popen(
            ["dotnet", str(dll.resolve()), "--urls", "http://127.0.0.1:0"],
            cwd=ROOT / "EpiJudge.Web",
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            errors="replace",
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        ) as server:
            try:
                for line in server.stdout:
                    match = re.search(
                        r"Now listening on: (http://127\.0\.0\.1:\d+)", line
                    )
                    if match:
                        break
                    print(line.rstrip())
                else:
                    raise RuntimeError("Test server failed to start")
                threading.Thread(
                    target=lambda: server.stdout.read(), daemon=True
                ).start()
                if language == "python":
                    check_collision(dll, env, match[1])
                    assert server.poll() is None
                    with socket.socket() as listener:
                        listener.bind(("127.0.0.1", 0))
                        listener.listen()
                        check_collision(
                            dll, env, f"http://127.0.0.1:{listener.getsockname()[1]}"
                        )
                        with socket.create_connection(
                            listener.getsockname(), timeout=5
                        ):
                            listener.settimeout(5)
                            listener.accept()[0].close()
                    print("Occupied ports preserved both listeners.")
                verify(match[1], language)
            finally:
                if server.poll() is None:
                    server.terminate()
                    server.wait(timeout=15)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--dll", type=Path, required=True)
    parser.add_argument("--language", choices=LANGUAGES, required=True)
    options = parser.parse_args()
    main(options.dll, options.language)
