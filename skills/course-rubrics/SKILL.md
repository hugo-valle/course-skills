---
name: course-rubrics
description: Build, review and export lab rubrics that hold up when students use AI. When a lab requires a video or code explanation, each task's points are split across a rating ladder (not implemented, some implementation, implemented, explained) so the explanation carries part of the grade. Writes the Canvas rubric import CSV. Use when asked to write, revise or audit a lab or programming-assignment rubric, to add an explanation tier, or to produce a Canvas rubric CSV.
---

# Course rubrics

A rubric that grades only passing code cannot tell a student's work from an AI's. When a lab requires an **Explanation** (a recorded walkthrough of the student's own code), the top rating on each task is reachable only by explaining it. Terms are in the course-skills `CONTEXT.md`.

Invocation: `/course-rubrics build <lab> | review <lab> | export <draft>`

Course details come from `COURSE.md`: "Lab stacks" (the lab-task-to-CLO table, the lab rubric path), "Lab delivery" (the `Explanation` field) and "Manual stages" (a student-facing video step). If `COURSE.md` or its "Lab delivery" section is missing, stop and suggest `/course-design`, which drafts `COURSE.md` using `course-md.md`.

Reference files in `reference/` (relative to this skill): `rubric-format.md` (draft file format and CSV layout), `rubric_tool.py` (lint and Canvas CSV export; `--self-test`).

## Rules

- **Draft first, write on approval.** Never edit a lab README or write a file in the repo before the instructor confirms what to write. The only unconfirmed files this skill writes are the draft and its CSV, both in the scratchpad or a path the instructor names.
- **Detect the explanation, never assume it.** The lab requires one when `COURSE.md` "Lab delivery" says so for that lab (or sets a course default) and the lab's README or task text asks for a video or walkthrough. If the two disagree, report it and ask which is right. If `COURSE.md` has no `Explanation` field, ask.
- **The explanation counts only on top of implemented work.** The Explained rating is "implemented and explained". A student who explains code that fails its tests lands on Some implementation at best.
- **Shares are defaults, not constants.** 0 / 25 / 75 / 100 percent with an explanation, 0 / 25 / 100 without, unless `COURSE.md` sets `Shares`. A task whose points do not divide into whole or half points gets a warning from the tool; raise it with the instructor.
- **Not every task has something to explain.** A mechanical check (formatting, lint) or a task with no points of its own gets `n/a` in the Explained column and keeps the three-rating ladder. A task with no points is left out of the rubric and named in the report.
- **No explanation, no AI-resilience layer.** Build the three-rating ladder and say in the report that the rubric has no explanation tier. Never refuse.
- **Every criterion traces to a CLO** (`lab-contract.md`, per-task rubric). A task with no CLO is a finding, not a guess.
- **Rating descriptions are observable.** A grader can decide each one from the submission alone. A rating the skill cannot make observable is flagged for the instructor, not softened.
- Every finding cites `path:line` from `grep -n`, never an estimate.
- Never write the CSV by hand; run `rubric_tool.py export`.

## The explanation rating

Generate the standard wording from `COURSE.md` and let the instructor edit it. The default: the student walks through their own code for this task, says why they chose this approach, and answers a "what would break if…" prompt, in their own words and on camera. It never asks the student to disclose AI use; that is a course policy, not a rubric item.

## build

1. Read `COURSE.md`, the lab README and its task list, the test harness and any existing rubric. Show the tasks, their points and the CLO each traces to.
2. Detect the explanation (Rules). State the result, and the ladder it gives.
3. Draft the rubric file (`reference/rubric-format.md`) in the scratchpad. For each task write the Some implementation and Implemented descriptions from the task text and the tests: Implemented is "passes the test code" when a test exists, else a checklist of two or three observable items. Add the Explained description when the lab has an explanation.
4. **Ask about the optional lines** (`reference/rubric-format.md`, "Extras"); never add them unasked:
   - Git and GitHub workflow (default 10 points): at least one commit per task, each message saying what changed.
   - Submission completeness and clarity (default 5 points): the deliverables are all submitted, with the video (when the lab has an explanation) and the GitHub repository address.

   For each one wanted, ask for its points, and whether they add to the lab total or come out of the task points. Lab points is the sum of the tasks and the chosen extras. Write each Partly met and Met description from what the lab actually asks (for example, the number of tasks and where the student submits).
5. Run `rubric_tool.py lint` on the draft; fix every `error`, and raise each `warning`.
6. Show the draft in chat as a table, with the point value at each rating for each task. Ask which parts to keep. Write only those: the lab README grading table on approval, and the CSV in step 7.
7. Run `rubric_tool.py export <draft> -o <out.csv>` (default `<out.csv>` in the scratchpad). Report the path and the criteria count. Import in Canvas under Rubrics → Import.

## review

For an existing lab rubric (README grading table or rubric file). Each finding cites `path:line`.

1. A task graded only on tests passing, in a lab that requires an explanation.
2. A ladder whose points do not match the shares in `COURSE.md`, or do not rise with the rating.
3. A task criterion with no CLO (extras trace to none).
4. A rating description a grader cannot decide from the submission.
5. Task points that do not sum to the lab total.

Convert the table into a draft file and run `rubric_tool.py lint` for items 2, 3 and 5. Report the findings ranked, and offer `build` to fix them. Write nothing without approval.

## export

1. Run `rubric_tool.py lint <draft>`; stop on any `error`.
2. Run `rubric_tool.py export <draft> -o <out.csv>`.
3. Report the path, the criteria count and the ratings per criterion.
