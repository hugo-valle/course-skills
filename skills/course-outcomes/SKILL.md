---
name: course-outcomes
description: Develop, review and export a course's learning outcomes across three levels (ABET outcomes, course outcomes, module outcomes), map module outcomes to quizzes, discussions and programming assignments, check that every course outcome is assessed and that mastery thresholds have not changed unintentionally, and write the Canvas outcomes import CSV. Use when asked to write or revise course or module learning outcomes, align outcomes to ABET, check outcome coverage or assessment gaps, check mastery thresholds, or build the Canvas outcomes CSV.
---

# Course outcomes

Keep the three outcome levels aligned: ABET outcome ← course outcome (CLO) ← module outcome. Terms are in the course-skills `CONTEXT.md`.

Invocation: `/course-outcomes develop | review | export`

Course details come from `COURSE.md` at the repo root: "Outcomes" (below), "Syllabus" (CLO heading, grading), "Module layout" (artifact roots), "Quizzes" (coverage target, outcomes map), "Lab stacks" (the CLO each lab task traces to) and "Pointers" (tracker). If `COURSE.md` or its "Outcomes" section is missing, stop and suggest `/course-design`, which drafts `COURSE.md` using `course-md.md`.

Reference files in `reference/` (relative to this skill): `outcomes-map.md` (file format and export rules), `artifact-fit.md` (verb → artifact type advice), `outcomes_tool.py` (lint, threshold diff, CSV export; `--self-test`).

## COURSE.md "Outcomes"

Holds: the outcomes map path; the artifact types (default quiz, discussion, programming assignment) and, for each, where a graded item cites the outcome ID it assesses as a pattern that can be file-level, section-level or line-level (for example "quiz file `moduleNN_loK_*`", "discussion section *Connection to Learning Objectives*, bold `LOk`", "lab README grading table, CLO column"), plus how the course's numbering maps to IDs (`Module 3, LO 2` is `M03-LO2`); where the overview note lists a module's outcomes (heading and ID prefix pattern); the program's ABET outcome list source. A pattern the course has not settled is `unknown`; ask before using it.

## Rules

- **Draft first, write on approval.** Never write the outcomes map, syllabus, notes or an issue before the instructor confirms what to write. The only unconfirmed file this skill writes is its CSV and the scratch JSON, both in the scratchpad or a path the instructor names.
- **The program owns the ABET outcomes.** Never edit them or propose rewording them. Report a mismatch with the program's list, including a syllabus section that lists different ABET outcomes. ABET works at the degree level, so a course supports only some ABET outcomes: an unsupported one is not applicable, never a finding.
- **Module outcome text has one home**: the module's overview note. The outcomes map holds only IDs, short titles, parents and planned types.
- **Course outcomes and module outcomes are always assessed in the course itself.** Anything less is a gap. ABET outcomes are not: they are assessed only through the course outcomes that support them.
- **A CLO is assessed on evidence, never on the plan.** Evidence is a graded item that cites the outcome (directly, or through a module outcome that supports the CLO). Ungraded practice does not count. A graded item that cites no outcome is `unmapped`, not a gap. The citation level is the artifact type's pattern: a quiz file named for one outcome cites it for every question in the file.
- Every finding cites `path:line` from `grep -n`, never an estimate.
- Never generate the CSV by hand; run `outcomes_tool.py export`.

## develop

1. Read the syllabus CLOs, the ABET list and the outcomes map if it exists. Show what is there.
2. Draft or revise CLOs and module outcomes with one observable verb each. Say which ABET outcome(s), if any, each CLO supports, which CLO each module outcome supports, and suggest planned artifact types from `reference/artifact-fit.md` (advice only). Give the draft in chat, as the proposed outcomes-map tables and the proposed sentences for the syllabus and overview notes.
3. Run the draft through `outcomes_tool.py lint` on a scratch copy; fix what it reports.
4. Ask which parts to keep. Write only those, and the outcomes map only when it passes `lint`. A changed mastery threshold gets its `Reason` row now.

## review

1. **Structure.** Run `outcomes_tool.py lint <outcomes map>`; each line is a finding.
2. **Wording.** Compare each CLO `Description` with the syllabus text, and each module outcome ID with the overview note's list and, if "Quizzes" names one, the module outcomes file (the per-module Canvas CSV). A difference is a finding. Check that the ABET entries match the program's list.
3. **Evidence.** For every module outcome, find the graded items that cite it, per artifact type, using the citation patterns in "Outcomes". Build the table: outcome × artifact type, each cell `planned`, `found: <path:line>` , `planned, none found` or `found, not planned` (drift). A CLO is assessed when some graded item cites it or a module outcome supporting it. A CLO with none is an **outcome gap**. A module outcome with a planned type and no item is a gap; a quiz module outcome below the "Quizzes" coverage target is a finding. List graded items that cite no outcome as `unmapped`.
4. **Thresholds.** Run `outcomes_tool.py thresholds-diff <file>` (baseline `HEAD`; `--ref` for another). Each change with a recorded reason is reported as intentional; each with `NO REASON RECORDED` is a finding, as is a threshold in the syllabus that differs from the file.
5. **Report** in chat: the three-level mapping table (the ABET outcomes this course supports and the CLOs that carry them; the rest are listed as not applicable), the evidence table, the findings ranked (gap, drift, wording, unmapped, threshold), each with `path:line`.
6. **Gaps become issues.** Draft one proposal per gap (or per group sharing a fix) using the `course-design` skill's `reference/proposal-template.md`, with `type: content` and the CLO as `trace`. Present them and wait for approval by name. Then, following the tracker doc "Pointers" names: show the issue list and wait for a go-ahead before the first `gh` write; create one umbrella issue `Outcomes review <Term YYYY>` labelled `course-level`, one child per approved proposal labelled `outcomes-gap`, linked as sub-issues, and add the children to the umbrella body as a task list. Publish nothing unapproved.

## export

1. Run `outcomes_tool.py lint`; stop on any `error`. Report each `gap` and export anyway.
2. Extract each module outcome sentence from the overview notes (pattern in "Outcomes") into `{"M05-LO2": "sentence"}` in the scratchpad, copying words exactly. Stop and ask when a note has no sentence for an ID.
3. Run `outcomes_tool.py export <file> --module-text <json> -o <out.csv>`; the default `<out.csv>` goes in the scratchpad.
4. Report the path, the row count and the group layout. Import in Canvas under Outcomes → Import; reimporting the same file updates outcomes in place. Rubrics are out of scope.
