#!/usr/bin/env python3
"""Lint an outcomes map, diff its mastery thresholds, and write the Canvas outcomes CSV.

  outcomes_tool.py lint FILE
  outcomes_tool.py thresholds-diff FILE [--ref REF]
  outcomes_tool.py export FILE --module-text TEXT.json -o OUT.csv
  outcomes_tool.py --self-test

The file format is in outcomes-map.md. Exit 0: clean. Exit 1: findings (printed, one per line).
Exit 2: the file cannot be read or parsed.
"""
import csv
import json
import re
import subprocess
import sys
from pathlib import Path

CALC = {"decaying_average": (1, 99), "n_mastery": (1, 5), "highest": None, "latest": None}


class Bad(Exception):
    pass


def cells(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]


def parse(text):
    """Return {section heading: list of row dicts} for every pipe table under a '## ' heading."""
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


def load(path):
    try:
        s = parse(Path(path).read_text())
    except OSError as e:
        raise Bad(str(e))
    for need in ("Settings", "Rating scale", "ABET outcomes", "Course outcomes", "Module outcomes"):
        if need not in s:
            raise Bad(f"missing section '## {need}'")
    settings = {r["Setting"]: r["Value"] for r in s["Settings"]}
    for k in ("Course code", "ABET outcomes in Canvas", "Mastery points", "Calculation method", "Calculation value"):
        if k not in settings:
            raise Bad(f"Settings has no '{k}'")
    return s, settings


def ids(rows):
    return [r["ID"] for r in rows]


def effective_thresholds(s, settings):
    """{outcome id: (mastery points, method, value)} for every CLO and module outcome."""
    default = (settings["Mastery points"], settings["Calculation method"], settings["Calculation value"])
    over = {r["Outcome"]: (r["Mastery points"], r["Method"], r["Value"]) for r in s.get("Thresholds", [])}
    return {i: over.get(i, default) for i in ids(s["Course outcomes"]) + ids(s["Module outcomes"])}, over


def guid(row, settings):
    return row.get("Guid", "").strip() or f"{settings['Course code']}-{row['ID']}"


GAPS = ("no module outcome supports it", "no planned artifact type")


def is_gap(msg):
    return any(g in msg for g in GAPS)


def marks(row):
    return [k for k, v in row.items() if k not in ("ID", "Title", "Supports", "Guid") and v.strip()]


def lint(s, settings):
    out = []
    scale = [r["Points"] for r in s["Rating scale"]]
    pts = [float(p) for p in scale]
    if pts != sorted(pts, reverse=True) or len(set(pts)) != len(pts):
        out.append("Rating scale: points must be unique and listed highest first")
    abet, clo, mod = ids(s["ABET outcomes"]), ids(s["Course outcomes"]), ids(s["Module outcomes"])
    allids = abet + clo + mod
    for i in sorted({x for x in allids if allids.count(x) > 1}):
        out.append(f"{i}: ID used more than once")
    sup = {}
    seen = {}
    for r in s["ABET outcomes"] + s["Course outcomes"] + s["Module outcomes"]:
        g = guid(r, settings)
        if g in seen:
            out.append(f"{r['ID']}: Canvas guid {g} already used by {seen[g]}")
        seen[g] = r["ID"]
    for r in s["Course outcomes"]:
        sup[r["ID"]] = [x.strip() for x in r["Supports"].split(",") if x.strip()]
        for a in sup[r["ID"]]:
            if a not in abet:
                out.append(f"{r['ID']}: supports unknown ABET outcome {a}")
    covered = set()
    for r in s["Module outcomes"]:
        parents = [x.strip() for x in r["Supports"].split(",") if x.strip()]
        if not parents:
            out.append(f"{r['ID']}: supports no course outcome")
        for c in parents:
            covered.add(c)
            if c not in clo:
                out.append(f"{r['ID']}: supports unknown course outcome {c}")
        if not marks(r):
            out.append(f"{r['ID']}: no planned artifact type")
    for c in clo:
        if c not in covered:
            out.append(f"{c}: no module outcome supports it; it needs a graded item of its own")
    eff, over = effective_thresholds(s, settings)
    for o in over:
        if o not in eff:
            out.append(f"Thresholds: unknown outcome {o}")
    for i, (mp, m, v) in eff.items():
        if mp not in scale:
            out.append(f"{i}: mastery points {mp} is not in the rating scale")
        if m not in CALC:
            out.append(f"{i}: unknown calculation method {m}")
        elif CALC[m]:
            lo, hi = CALC[m]
            if not v.isdigit() or not lo <= int(v) <= hi:
                out.append(f"{i}: {m} needs a value from {lo} to {hi}, not '{v}'")
        elif v:
            out.append(f"{i}: {m} takes no value, found '{v}'")
    return out


def baseline_text(path, ref):
    d = Path(path).resolve().parent
    try:
        prefix = subprocess.run(["git", "-C", str(d), "rev-parse", "--show-prefix"], capture_output=True, text=True, check=True).stdout.strip()
        return subprocess.run(["git", "-C", str(d), "show", f"{ref}:{prefix}{Path(path).name}"], capture_output=True, text=True, check=True).stdout
    except subprocess.CalledProcessError:
        return None


def diff_thresholds(path, ref, text=None):
    s, settings = load(path)
    new, over = effective_thresholds(s, settings)
    old_text = text if text is not None else baseline_text(path, ref)
    if old_text is None:
        return [f"no committed version of the file at {ref}; nothing to compare"]
    old_s = parse(old_text)
    old_settings = {r["Setting"]: r["Value"] for r in old_s["Settings"]}
    old, _ = effective_thresholds(old_s, old_settings)
    out = []
    for i in sorted(set(old) | set(new)):
        if i not in new:
            out.append(f"{i}: outcome removed (was {old[i]})")
        elif i not in old:
            out.append(f"{i}: new outcome, threshold {new[i]}")
        elif old[i] != new[i]:
            why = next((r["Reason"] for r in s.get("Thresholds", []) if r["Outcome"] == i), "")
            tag = f"reason: {why}" if why else "NO REASON RECORDED"
            out.append(f"{i}: threshold changed {old[i]} -> {new[i]} ({tag})")
    return out


def export(s, settings, texts, path_out):
    code = settings["Course code"]
    scale = [(r["Points"], r["Name"]) for r in s["Rating scale"]]
    n = len(scale)
    header = ["vendor_guid", "object_type", "title", "description", "friendly_description", "display_name",
              "calculation_method", "calculation_int", "workflow_state", "parent_guids", "mastery_points", "ratings"] + [""] * (2 * n - 1)
    rows = []

    def group(guid, title, parent=""):
        rows.append([guid, "group", title, "", "", title, "", "", "active", parent, "", ""] + [""] * (2 * n - 1))

    def outcome(guid, oid, title, desc, parent, thr):
        mp, m, v = thr
        r = [guid, "outcome", f"{oid}: {title}", desc, "", title, m, v, "active", parent, mp, ""]
        flat = [x for p, name in scale for x in (p, name)]
        rows.append(r[:11] + flat)

    gg = {r["Group"]: r["Guid"] for r in s.get("Group guids", [])}

    def gid(key):
        return gg.get(key) or f"{code}-{key}"

    root = gid("ROOT")
    group(root, f"{code} outcomes")
    eff, _ = effective_thresholds(s, settings)
    default = (settings["Mastery points"], settings["Calculation method"], settings["Calculation value"])
    applicable = {a for r in s["Course outcomes"] for a in (x.strip() for x in r["Supports"].split(","))}
    abet_rows = [r for r in s["ABET outcomes"] if r["ID"] in applicable]
    if abet_rows and settings["ABET outcomes in Canvas"].lower() != "yes":
        group(gid("ABET"), "ABET outcomes", root)
        for r in abet_rows:
            outcome(guid(r, settings), r["ID"], r["Title"], r["Description"], gid("ABET"), default)
    group(gid("CLO"), "Course outcomes", root)
    for r in s["Course outcomes"]:
        outcome(guid(r, settings), r["ID"], r["Title"], f"{r['Description']} Supports: {r['Supports']}." if r["Supports"] else r["Description"], gid("CLO"), eff[r["ID"]])
    made = set()
    for r in s["Module outcomes"]:
        mod = r["ID"].split("-")[0]
        if mod not in made:
            made.add(mod)
            group(gid(mod), f"Module {mod.lstrip('Mm')}", root)
        if r["ID"] not in texts:
            raise Bad(f"{r['ID']}: no text in the module-text file")
        outcome(guid(r, settings), r["ID"], r["Title"], f"{texts[r['ID']]} Supports: {r['Supports']}.", gid(mod), eff[r["ID"]])
    with open(path_out, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)
    return len(rows)


def self_test():
    import tempfile
    doc = """# Outcomes
## Settings
| Setting | Value |
|---|---|
| Course code | ABC101 |
| ABET outcomes in Canvas | no |
| Mastery points | 3 |
| Calculation method | decaying_average |
| Calculation value | 65 |
## Rating scale
| Points | Name |
|---|---|
| 4 | Exceeds |
| 3 | Mastery |
| 2 | Approaching |
| 1 | Below |
## ABET outcomes
| ID | Title | Description |
|---|---|---|
| ABET1 | Solve | Solve problems. |
| ABET2 | Design | Design solutions. |
| ABET3 | Communicate | Communicate well. |
## Course outcomes
| ID | Title | Description | Supports |
|---|---|---|---|
| CLO1 | Analyze | Analyze a problem. | ABET1 |
| CLO2 | Build | Build a solution. | ABET1, ABET2 |
## Module outcomes
| ID | Title | Supports | Quiz | Discussion | Programming |
|---|---|---|---|---|---|
| M01-LO1 | Define | CLO1 | x | | |
| M02-LO1 | Implement | CLO2 | | | x |
## Thresholds
| Outcome | Mastery points | Method | Value | Reason |
|---|---|---|---|---|
"""
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "outcomes.md"
        p.write_text(doc)
        s, st = load(p)
        assert lint(s, st) == [], lint(s, st)
        # export
        t = Path(d) / "t.json"
        t.write_text(json.dumps({"M01-LO1": "Define a term.", "M02-LO1": "Implement a solution."}))
        out = Path(d) / "o.csv"
        n_rows = export(s, st, json.loads(t.read_text()), out)
        rows = list(csv.reader(open(out)))
        assert len(set(len(r) for r in rows)) == 1, "every row must have the same width"
        assert rows[0][:12] == ["vendor_guid", "object_type", "title", "description", "friendly_description", "display_name", "calculation_method", "calculation_int", "workflow_state", "parent_guids", "mastery_points", "ratings"]
        assert rows[0][12:] == [""] * 7
        by = {r[0]: r for r in rows[1:]}
        assert by["ABC101-CLO2"][9] == "ABC101-CLO" and by["ABC101-CLO2"][11:15] == ["4", "Exceeds", "3", "Mastery"]
        assert by["ABC101-M02-LO1"][9] == "ABC101-M02" and by["ABC101-M02"][2] == "Module 02"
        assert by["ABC101-ABET1"][9] == "ABC101-ABET"
        assert "ABC101-ABET3" not in by, "an ABET outcome no course outcome supports is not exported"
        assert n_rows == len(rows) - 1, "row count reported matches the file"
        assert list(csv.reader(open(out))) == rows
        # abet already in canvas: no ABET group or outcomes
        st2 = dict(st, **{"ABET outcomes in Canvas": "yes"})
        export(s, st2, json.loads(t.read_text()), out)
        assert not any(r[0].startswith("ABC101-ABET") for r in csv.reader(open(out)))
        # missing module text
        try:
            export(s, st, {}, out)
            raise AssertionError("missing module text must fail")
        except Bad:
            pass
        # existing guids are kept, and duplicates are caught
        mods = "## Module outcomes\n| ID | Title | Supports | Guid | Quiz | Discussion | Programming |\n|---|---|---|---|---|---|---|\n"
        head, tail = doc.split("## Module outcomes")[0], "## Thresholds" + doc.split("## Thresholds")[1]
        withg = head + mods + "| M01-LO1 | Define | CLO1 | o_mod1_define | x | | |\n| M02-LO1 | Implement | CLO2 | | | | x |\n" + tail
        st3 = {r["Setting"]: r["Value"] for r in parse(withg)["Settings"]}
        assert lint(parse(withg), st3) == [], lint(parse(withg), st3)
        export(parse(withg), st3, json.loads(t.read_text()), out)
        assert "o_mod1_define" in {r[0] for r in csv.reader(open(out))}
        dup = head + mods + "| M01-LO1 | Define | CLO1 | g1 | x | | |\n| M02-LO1 | Implement | CLO2 | g1 | | | x |\n" + tail
        assert any("already used" in x for x in lint(parse(dup), st3)), lint(parse(dup), st3)
        # a course with no ABET mapping: no ABET checks, no ABET group
        noabet = (doc.split("## ABET outcomes")[0] + "## ABET outcomes\n| ID | Title | Description |\n|---|---|---|\n"
                  + "## Course outcomes\n| ID | Title | Description | Supports |\n|---|---|---|---|\n| CLO1 | Analyze | Analyze a problem. | |\n| CLO2 | Build | Build a solution. | |\n"
                  + "## Module outcomes" + doc.split("## Module outcomes")[1])
        s4 = parse(noabet)
        st4 = {r["Setting"]: r["Value"] for r in s4["Settings"]}
        assert s4["ABET outcomes"] == [] and lint(s4, st4) == [], lint(s4, st4)
        export(s4, st4, json.loads(t.read_text()), out)
        assert not any("ABET" in r[0] for r in csv.reader(open(out))), "no ABET group when there are no ABET outcomes"
        # existing group guids are kept
        gmap = withg + "## Group guids\n| Group | Guid |\n|---|---|\n| M01 | g_mod1 |\n"
        sg = parse(gmap)
        export(sg, st3, json.loads(t.read_text()), out)
        gr = {r[0]: r for r in csv.reader(open(out))}
        assert gr["g_mod1"][1] == "group" and gr["o_mod1_define"][9] == "g_mod1" and gr["ABC101-M02-LO1"][9] == "ABC101-M02"
        # gaps are reported but never block an export
        assert is_gap("CLO2: no module outcome supports it") and not is_gap("CLO1: supports unknown ABET outcome ABET9")
        # lint findings
        bad = doc.replace("| CLO2 | Build | Build a solution. | ABET1, ABET2 |", "| CLO2 | Build | Build a solution. | ABET1 |")
        bad = bad.replace("| M02-LO1 | Implement | CLO2 | | | x |", "| M02-LO1 | Implement | CLO9 | | | |")
        bad = bad.replace("| Mastery points | 3 |", "| Mastery points | 5 |")
        got = "\n".join(lint(*(lambda q: (parse(q), {r["Setting"]: r["Value"] for r in parse(q)["Settings"]}))(bad)))
        assert "ABET3" not in got and "ABET2" not in got, "unsupported ABET outcomes are not findings"
        for want in ("M02-LO1: supports unknown course outcome CLO9",
                     "M02-LO1: no planned artifact type", "CLO2: no module outcome supports it", "mastery points 5 is not in the rating scale"):
            assert want in got, (want, got)
        # threshold diff
        p2 = Path(d) / "new.md"
        p2.write_text(doc.replace("| Mastery points | 3 |", "| Mastery points | 4 |"))
        diff = diff_thresholds(p2, "HEAD", text=doc)
        assert diff and all("NO REASON RECORDED" in x for x in diff), diff
        p2.write_text(doc + "| CLO1 | 4 | decaying_average | 65 | Raised after the audit. |\n")
        diff = diff_thresholds(p2, "HEAD", text=doc)
        assert diff == ["CLO1: threshold changed ('3', 'decaying_average', '65') -> ('4', 'decaying_average', '65') (reason: Raised after the audit.)"], diff
        assert diff_thresholds(p, "HEAD", text=doc) == []
    print("ok")


def main(argv):
    if argv[:1] == ["--self-test"]:
        return self_test() or 0
    try:
        if argv[:1] == ["lint"] and len(argv) == 2:
            found = [("gap: " if is_gap(f) else "error: ") + f for f in lint(*load(argv[1]))]
        elif argv[:1] == ["thresholds-diff"] and len(argv) in (2, 4) and (len(argv) == 2 or argv[2] == "--ref"):
            found = diff_thresholds(argv[1], argv[3] if len(argv) == 4 else "HEAD")
        elif argv[:1] == ["export"] and len(argv) == 6 and argv[2] == "--module-text" and argv[4] == "-o":
            s, st = load(argv[1])
            found = lint(s, st)
            errors = [f for f in found if not is_gap(f)]
            if errors:
                print("\n".join(errors))
                print("export: fix these errors before importing", file=sys.stderr)
                return 1
            for f in found:
                print(f"gap (exported anyway): {f}", file=sys.stderr)
            n = export(s, st, json.loads(Path(argv[3]).read_text()), argv[5])
            print(f"wrote {n} rows to {argv[5]}")
            return 0
        else:
            print(__doc__)
            return 2
    except (Bad, json.JSONDecodeError, OSError) as e:
        print(f"outcomes_tool: {e}", file=sys.stderr)
        return 2
    print("\n".join(found) if found else "clean")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
