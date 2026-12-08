# course-skills

Shared skills and agents for building university courses.

## Language

**Course repo**: A repository holding one course. Describes itself in a `COURSE.md`.

**Module**: One unit of a course, with notes, quizzes, exercises and discussion.

**Reviewer**: A read-only agent that checks one module along one axis: accuracy, style or alignment.

**Course outcome (CLO)**: What a student can do at the end of the course. Supports one or more ABET outcomes. Older files call it a "learning objective"; it is the same thing.

**Module outcome**: What a student can do at the end of one module. Supports one or more course outcomes; its text lives in the module's overview note.

**Assessed**: A course outcome is assessed when at least one graded item measures it, directly or through a module outcome that supports it. Ungraded practice does not count.

**Mastery threshold**: The score at which an outcome counts as met: Canvas mastery points plus the calculation method, and any pass score the syllabus states per outcome. A change to it needs a recorded reason.

**Outcome gap**: An outcome with no graded assessment, an orphan module outcome, or an ABET outcome no course outcome supports. Becomes an issue once the instructor approves.

**ABET outcome**: One of the program's fixed student outcomes that an accredited program must show its courses support. The program owns the list; a course maps to it and never edits it.

**Student run**: An attempt at one lab by an agent that knows only what a student knows (the student folder, public references, and the tracking issue if there is one), to find friction before release. It reports; it does not fix.
