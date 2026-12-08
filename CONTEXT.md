# course-skills

Shared skills and agents for building university courses.

## Language

**Course repo**: A repository holding one course. Describes itself in a `COURSE.md`.

**Module**: One unit of a course, with notes, quizzes, exercises and discussion.

**Reviewer**: A read-only agent that checks one module along one axis: accuracy, style or alignment.

**Course outcome (CLO)**: What a student can do at the end of the course. Always assessed in the course. May support zero or more ABET outcomes. Older files call it a "learning objective"; it is the same thing.

**Module outcome**: What a student can do at the end of one module. Supports one or more course outcomes and is always assessed in the course; its text lives in the module's overview note.

**Assessed**: A course outcome is assessed when at least one graded item measures it, directly or through a module outcome that supports it. Ungraded practice does not count.

**Mastery threshold**: The score at which an outcome counts as met: Canvas mastery points plus the calculation method, and any pass score the syllabus states per outcome. A change to it needs a recorded reason.

**Outcome gap**: A course outcome or module outcome with no graded assessment in the course, or a module outcome that supports no course outcome. An ABET outcome the course does not support is not a gap. Becomes an issue once the instructor approves.

**ABET outcome**: One of the degree program's fixed student outcomes. ABET works at the degree level, so a course supports only some of them, and the rest are simply not applicable to it. The program owns the list; a course maps to it and never edits it. A course's ABET outcomes are assessed through the course outcomes that support them.

**Student run**: An attempt at one lab by an agent that knows only what a student knows (the student folder, public references, and the tracking issue if there is one), to find friction before release. It reports; it does not fix.

**Task rubric**: The grading criterion for one lab task. It has a point total, traces to a course outcome, and rates the student's work on a ladder of ratings.

**Explanation**: A student's recorded walkthrough of their own code, in their own words. A lab either requires one or it does not. It shows the student understands work that an AI tool may have helped produce.

**Rating ladder**: The ordered ratings of a task rubric, from not implemented to the top rating. In a lab that requires an explanation, the top rating is Explained, which means implemented and explained, and it is reachable only from Implemented. The default point shares are 0%, 25%, 75% and 100%.
