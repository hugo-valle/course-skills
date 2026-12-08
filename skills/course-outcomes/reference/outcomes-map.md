# Outcomes map

The outcomes map is one Markdown file. `COURSE.md` ("Outcomes") gives its path (suggested `outcomes_map.md`). It is not the per-module Canvas outcomes CSV that some courses keep and call their "outcomes file"; it holds the mapping between the three levels. `outcomes_tool.py` reads it, so keep the section names and column names exactly as below. Every section is a `##` heading followed by one pipe table. Extra prose between sections is ignored.

## Sections

**Settings** (`Setting`, `Value`). One row each for:

| Setting | Value |
|---|---|
| Course code | Short code used in every Canvas `vendor_guid` (for example `ABC101`). Never change it once outcomes are imported |
| ABET outcomes in Canvas | `yes` if the program's outcomes already exist in Canvas, else `no` |
| Mastery points | Default mastery points; must be one of the rating scale's points |
| Calculation method | `decaying_average`, `n_mastery`, `highest` or `latest` |
| Calculation value | `decaying_average`: 1 to 99. `n_mastery`: 1 to 5. `highest`, `latest`: empty |

**Rating scale** (`Points`, `Name`). One row per level, highest points first, the same for every outcome. Canvas takes at most as many levels as you list here; four is typical.

**ABET outcomes** (`ID`, `Title`, `Description`, optional `Guid`). The program's list, copied verbatim and never edited by this skill. IDs are the program's own, written without spaces (`ABET1`). List the program's whole set. A course supports only some of them: an outcome no course outcome supports is not applicable to this course, never a finding, and is left out of the export. A course that does not map to ABET leaves the table empty (header only).

**Course outcomes** (`ID`, `Title`, `Description`, `Supports`, optional `Guid`). IDs are `CLO1`, `CLO2`, … as the syllabus cites them. `Description` is the outcome sentence, word for word as in the syllabus. `Supports` is a comma-separated list of ABET IDs.

**Module outcomes** (`ID`, `Title`, `Supports`, optional `Guid`, then one column per artifact type). IDs are `M<NN>-LO<k>` (`M05-LO2`), the course's own numbering of that module's outcomes. `Title` is a short label, not the outcome sentence: the sentence lives in the module's overview note and stays the only copy. `Supports` is a comma-separated list of course outcome IDs. Each artifact-type column holds `x` when that type is planned to assess the outcome, else it is empty. The columns are the artifact types `COURSE.md` ("Outcomes") lists.

**Thresholds** (`Outcome`, `Mastery points`, `Method`, `Value`, `Reason`). Optional rows that override the Settings default for one outcome. A row changed since the last commit needs a `Reason`. An outcome with no row uses the default.

**Group guids** (`Group`, `Guid`). Optional. Overrides the guid of an export group so groups a course has already imported keep theirs. `Group` is `ROOT`, `ABET`, `CLO` or a module code such as `M03`.

## Rules the tool checks (`lint`)

`lint` labels each finding `error` (the CSV would be wrong: unknown references, duplicate IDs or guids, a mastery value outside the scale) or `gap` (a coverage hole the course should decide on). `export` stops on errors only and prints gaps as warnings, because a gap becomes an issue, not a blocked import.

- Every `Supports` entry names an existing ABET outcome. A course outcome may support none, and an ABET outcome may be supported by none.
- Every module outcome supports at least one existing course outcome and has at least one planned artifact type.
- A course outcome no module outcome supports is reported as needing a graded item of its own.
- IDs are unique, and so are Canvas guids; mastery points are in the rating scale; the calculation value fits the method.

## Canvas export

`export` writes the Canvas outcomes import CSV (header as in `docs/canvas_templates/import_outcomes_template.csv` in the course-skills repo):

- One root group `<code> outcomes`. Under it: a group `ABET outcomes` holding only the ABET outcomes some course outcome supports (only when "ABET outcomes in Canvas" is `no`), a group `Course outcomes`, and one group `Module <NN>` per module.
- Canvas outcomes have one or more parent *groups*, and an outcome cannot be a parent. So the CLO → ABET mapping cannot be a Canvas hierarchy. It stays in this file, and each course outcome's description ends with `Supports: <ABET IDs>.`
- `vendor_guid` is the row's `Guid` when it has one, so outcomes a course has already imported keep their guids and a reimport updates them. Otherwise it is `<code>-<ID>`. Group guids are `<code>-ROOT`, `<code>-ABET`, `<code>-CLO`, `<code>-M<NN>`. Existing guids are filled in once, from the course's current CSVs. Reimporting the same map updates outcomes in place.
- A title is `<ID>: <Title>`; the display name is the bare title.
- A module outcome's description is its sentence, which the tool does not read from the notes: the skill extracts each sentence from the overview notes into a JSON file `{"M05-LO2": "sentence", …}` (`--module-text`). A module outcome with no sentence stops the export.
