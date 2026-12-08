# Rubric draft format

One Markdown file per lab, kept in the scratchpad until the instructor approves it. `rubric_tool.py` reads it.

## Settings

A pipe table `| Setting | Value |`:

| Setting | Value |
|---|---|
| Rubric name | Canvas rubric title, for example `Lab 3 Linked Lists` |
| Lab points | The lab's total points. The task points must sum to it |
| Explanation | `video` if the lab requires an explanation, else `none` |
| Shares | Optional. Percent of a task's points at each rating, lowest first. Default `0/25/75/100` with a video, `0/25/100` with none. Must start at 0, end at 100 and increase |

## Tasks

A pipe table, one row per lab task, every cell on one line:

| Column | Content |
|---|---|
| Task | Short unique name, `T1 Insert at head`. It becomes the Canvas criterion name |
| Points | The task's points |
| CLO | `CLO3` or `CLO1, CLO2`. The outcome the task traces to (`lab-contract.md`) |
| Some implementation | What the grader sees at the 25% rating: observable, no test pass yet |
| Implemented | What the grader sees at the 75% rating: the test code passes, or a checklist of two or three observable items when the task has no test |
| Explained | Only with `Explanation: video`. The top rating: implemented, and the video shows the student's own understanding |

The rating `Not implemented` is fixed text and is not a column.

## Output

`rubric_tool.py export` writes the Canvas native import layout in `docs/canvas_templates/import_rubric_template.csv`: one row per criterion, ratings highest first, `Criteria Enable Range` `false`, and `Rating Name, Rating Description, Rating Points` repeated once per rating. Import it in Canvas under Rubrics → Import.
