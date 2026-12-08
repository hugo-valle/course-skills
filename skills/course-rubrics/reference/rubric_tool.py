#!/usr/bin/env python3
"""Lint a lab rubric draft and write the Canvas rubric import CSV.

  rubric_tool.py lint FILE
  rubric_tool.py export FILE -o OUT.csv
  rubric_tool.py --self-test

The file format is in rubric-format.md. Exit 0: clean. Exit 1: findings (printed, one per line,
`error:` or `warning:`). Exit 2: the file cannot be read or parsed. `export` stops on any `error`
and writes the CSV despite warnings. The CSV follows docs/canvas_templates/import_rubric_template.csv.
"""
import csv
import re
import sys
import tempfile
from pathlib import Path

DEFAULT_SHARES = {"video": [0, 25, 75, 100], "none": [0, 25, 100]}
NAMES = {"video": ["Not implemented", "Some implementation", "Implemented", "Explained"],
         "none": ["Not implemented", "Some implementation", "Implemented"]}
TASK_COLS = ["Task", "Points", "CLO", "Some implementation", "Implemented"]
HEADER = ["Rubric Name", "Criteria Name", "Criteria Description", "Criteria Enable Range"]


class Bad(Exception):
    pass


def cells(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]


def parse(text):
    sections, name, rows, head = {}, None, [], None
    for line in text.splitlines() + ["## "]:
        if line.startswith("## "):
            if name is not None:
                sections[name] = rows
            name, rows, head = line[3:].strip(), [], None
        elif line.lstrip().startswith("|"):
            c = cells(line)
            if head is None:
                head = c
            elif not all(re.fullmatch(r":?-{3,}:?", x) for x in c):
                if len(c) != len(head):
                    raise Bad(f"{name}: row has {len(c)} cells, header has {len(head)}: {line.strip()}")
                rows.append(dict(zip(head, c)))
    return sections


def num(s):
    try:
        return float(s)
    except (TypeError, ValueError):
        return None


def fmt(x):
    return f"{x:.2f}".rstrip("0").rstrip(".")


def load(path):
    try:
        s = parse(Path(path).read_text())
    except OSError as e:
        raise Bad(str(e))
    for need in ("Settings", "Tasks"):
        if need not in s:
            raise Bad(f"missing section '## {need}'")
    settings = {r.get("Setting", ""): r.get("Value", "") for r in s["Settings"]}
    for k in ("Rubric name", "Lab points", "Explanation"):
        if not settings.get(k):
            raise Bad(f"Settings has no '{k}'")
    if settings["Explanation"] not in DEFAULT_SHARES:
        raise Bad("Settings 'Explanation' must be 'video' or 'none'")
    return s, settings


def shares(settings):
    mode = settings["Explanation"]
    raw = settings.get("Shares", "").strip()
    if not raw:
        return list(DEFAULT_SHARES[mode])
    out = [num(x) for x in raw.split("/")]
    if None in out:
        raise Bad(f"Settings 'Shares' is not numbers separated by '/': {raw}")
    return out


def ratings(task, mode, sh):
    """Return [(name, description, points)] highest first."""
    p = num(task["Points"])
    descs = {"Not implemented": "Nothing submitted for this task, or nothing that attempts it.",
             "Some implementation": task["Some implementation"],
             "Implemented": task["Implemented"]}
    if mode == "video":
        descs["Explained"] = task["Explained"]
    return [(n, descs[n], round(p * s / 100, 2)) for n, s in zip(NAMES[mode], sh)][::-1]


def lint(s, settings):
    out = []
    mode = settings["Explanation"]
    try:
        sh = shares(settings)
    except Bad as e:
        return [f"error: {e}"]
    if len(sh) != len(NAMES[mode]):
        out.append(f"error: Shares has {len(sh)} values; Explanation '{mode}' needs {len(NAMES[mode])}")
    elif sh[0] != 0 or sh[-1] != 100 or any(a >= b for a, b in zip(sh, sh[1:])):
        out.append(f"error: Shares must start at 0, end at 100 and increase: {'/'.join(fmt(x) for x in sh)}")
    cols = TASK_COLS + (["Explained"] if mode == "video" else [])
    total = 0.0
    seen = set()
    for i, t in enumerate(s["Tasks"], 1):
        who = t.get("Task") or f"row {i}"
        for c in cols:
            if not t.get(c):
                out.append(f"error: {who}: empty '{c}'")
        if t.get("Task") in seen:
            out.append(f"error: {who}: duplicate task")
        seen.add(t.get("Task"))
        p = num(t.get("Points"))
        if p is None or p <= 0:
            out.append(f"error: {who}: Points must be a positive number")
            continue
        total += p
        if len(sh) == len(NAMES[mode]):
            for share, name in zip(sh, NAMES[mode]):
                v = p * share / 100
                if abs(v - round(v, 2)) > 1e-9 or abs(v * 2 - round(v * 2)) > 1e-9:
                    out.append(f"warning: {who}: {name} is {fmt(v)} points; use a task total that gives whole or half points")
                    break
        if t.get("CLO") and not re.fullmatch(r"CLO\d+(\s*,\s*CLO\d+)*", t["CLO"]):
            out.append(f"error: {who}: CLO '{t['CLO']}' is not like CLO3 or CLO1, CLO2")
        for c in cols[3:]:
            if any(ch in t.get(c, "") for ch in "\n\r"):
                out.append(f"error: {who}: '{c}' must be one line")
    lab = num(settings["Lab points"])
    if lab is None:
        out.append("error: Lab points is not a number")
    elif abs(total - lab) > 1e-9:
        out.append(f"error: task points sum to {fmt(total)}, Lab points is {fmt(lab)}")
    if not s["Tasks"]:
        out.append("error: no tasks")
    return out


def export(s, settings, path_out):
    mode = settings["Explanation"]
    sh = shares(settings)
    n = len(NAMES[mode])
    head = HEADER + ["Rating Name", "Rating Description", "Rating Points"] * n
    with open(path_out, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(head)
        for t in s["Tasks"]:
            desc = f"{t['Points']} points. Traces to {t['CLO']}."
            row = [settings["Rubric name"], t["Task"], desc, "false"]
            for name, d, pts in ratings(t, mode, sh):
                row += [name, d, fmt(pts)]
            w.writerow(row)
    return len(s["Tasks"]), n


def self_test():
    good = """## Settings
| Setting | Value |
|---|---|
| Rubric name | Lab 1 |
| Lab points | 30 |
| Explanation | video |

## Tasks
| Task | Points | CLO | Some implementation | Implemented | Explained |
|---|---|---|---|---|---|
| T1 Write f | 20 | CLO2 | Function exists but fails tests | Passes the test code | Video explains the code in the student's own words |
| T2 Write g | 10 | CLO2, CLO3 | Stub only | Passes tests | Video explains g |
"""
    d = Path(tempfile.mkdtemp())
    p = d / "r.md"
    p.write_text(good)
    s, st = load(p)
    assert lint(s, st) == [], lint(s, st)
    out = d / "o.csv"
    assert export(s, st, out) == (2, 4)
    rows = list(csv.reader(out.open()))
    assert rows[0][:7] == HEADER + ["Rating Name", "Rating Description", "Rating Points"][:3], rows[0]
    assert [rows[1][i] for i in (6, 9, 12, 15)] == ["20", "15", "5", "0"], rows[1]
    assert [rows[1][i] for i in (4, 10)] == ["Explained", "Some implementation"]
    assert rows[2][6] == "10" and rows[2][12] == "2.5"
    # a 3-rating ladder when there is no explanation
    none = good.replace("| Explanation | video |", "| Explanation | none |")
    p.write_text(none)
    s, st = load(p)
    assert lint(s, st) == []
    export(s, st, out)
    r = list(csv.reader(out.open()))
    assert len(r[1]) == 4 + 9 and [r[1][i] for i in (6, 9, 12)] == ["20", "5", "0"], r[1]
    # findings
    bad = good.replace("| Lab points | 30 |", "| Lab points | 40 |").replace("CLO2, CLO3", "x").replace("| 20 | CLO2 |", "| 7 | CLO2 |")
    p.write_text(bad)
    s, st = load(p)
    f = lint(s, st)
    assert any("sum to 17" in x for x in f), f
    assert any("CLO 'x'" in x for x in f), f
    assert any(x.startswith("warning: T1") for x in f), f
    p.write_text(good.replace("| Explanation | video |", "| Explanation | video |\n| Shares | 0/80/20/100 |"))
    s, st = load(p)
    assert any("increase" in x for x in lint(s, st))
    p.write_text(good.replace("| Passes the test code |", "|  |"))
    s, st = load(p)
    assert any("empty 'Implemented'" in x for x in lint(s, st))
    p.write_text("## Settings\n| Setting | Value |\n|---|---|\n| Explanation | maybe |\n")
    try:
        load(p)
        raise AssertionError("expected Bad")
    except Bad:
        pass
    print("self-test ok")


def main(argv):
    if argv[1:] == ["--self-test"]:
        self_test()
        return 0
    if len(argv) < 3 or argv[1] not in ("lint", "export"):
        print(__doc__)
        return 2
    try:
        s, settings = load(argv[2])
    except Bad as e:
        print(f"cannot read: {e}")
        return 2
    found = lint(s, settings)
    for line in found:
        print(line)
    if argv[1] == "lint":
        return 1 if found else 0
    if any(x.startswith("error") for x in found):
        print("export stopped: fix the errors above")
        return 1
    if "-o" not in argv or argv.index("-o") + 1 >= len(argv):
        print("export needs -o OUT.csv")
        return 2
    out = argv[argv.index("-o") + 1]
    n, r = export(s, settings, out)
    print(f"wrote {out}: {n} criteria, {r} ratings each")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
