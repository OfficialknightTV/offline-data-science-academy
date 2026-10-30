# Offline Data Science Academy - Full Build Blueprint

## Purpose

Build a local, offline-first academy that takes a learner from computer basics to independently delivering professional Data Science work. The product is not a library of reading material. It is a practical learning system that repeatedly makes the learner understand, recall, apply, debug, analyze, build, explain, and work independently.

## Learner context

The primary learner may begin with no programming, terminal, mathematics, or data-tool experience. The product therefore cannot assume they know how to install software, open a terminal, run a file, interpret an error, or organize a project.

Every major tool must teach both:

1. **What** it is, why it exists, when to use it, and its limits.
2. **How** to install, launch, configure, use, troubleshoot, and apply it independently.

Guidance deliberately recedes:

```text
Guided -> Partially guided -> Independent -> No-tutorial challenge -> Ambiguous professional task
```

## Product context and boundaries

The Academy is a local learning control center, not an internet-dependent course platform, a cloud IDE, or an enterprise learning-management system.

### Must work offline

- Lessons, curriculum, search, notes, exercises, assessments, projects, datasets, progress, and recommendations.
- Python and SQL practice in controlled local environments.
- Local Jupyter use when installed.

### Explicit boundaries

- Code execution must never expose Academy files or personal data to learner programs.
- Completion is not mastery. Mastery needs practical and repeated evidence.
- Curriculum content stays in structured files, not scattered through backend code.
- Advanced content is released only when it has high-quality lessons, valid exercises, and achievable projects.

## What to build

| System | Purpose | Learner value | Core implementation |
| --- | --- | --- | --- |
| Curriculum engine | Organize learning progression | Always knows what to learn next and why | Levels -> modules -> units -> lessons, prerequisites, metadata |
| Lesson engine | Teach concepts and tool workflows | Can understand and operate tools | Markdown + JSON metadata, goals, walkthroughs, errors, practice |
| Practice engine | Turn concepts into demonstrated skills | Gets feedback while writing real code/SQL | Exercises, hints, solutions, attempts, safe runners |
| Assessment engine | Test ability beyond recall | Proves independent competence | Quizzes, practical assessments, exams, rubrics |
| Dataset library | Supply realistic offline data | Learns on messy, documented data | Versioned CSV/SQLite data, README, schema, dictionary, license |
| Project engine | Build portfolio-quality work | Applies combined skills to realistic problems | Briefs, deliverables, rubrics, checklists, submissions |
| Mastery and recommendations | Find weak areas and next steps | Receives evidence-based recovery paths | Weighted evidence, prerequisites, spaced review, recommendations |
| Notes and search | Support active learning | Can retain and find personal/course knowledge | Local notes, tags, SQLite full-text search |
| Jupyter integration | Teach notebook workflow | Can conduct analysis in standard notebooks | Templates, local launch instructions, notebook validation |
| Operations and QA | Make it dependable for beginners | Can install, back up, recover, and troubleshoot | Health checks, backup/restore, tests, validation |

## Architecture context

```text
Browser UI
    |
Local Python HTTP API
    |
Services: curriculum | practice | SQL | datasets | projects | mastery | search | tutor
    |
SQLite learner database <---- structured local content files
    |
Isolated exercise workspaces / isolated SQL databases / optional local Jupyter
```

Keep the current lightweight Python server unless a real product need justifies FastAPI. A framework migration must preserve the service contracts, SQLite schema, content format, and tests.

### Data ownership

- `content/`: authored course material; safe to update from a new release.
- `datasets/`: shipped, documented learning data; never mixed with learner progress.
- `database/academy.db`: personal learner state; must be preserved and backed up.
- `workspace/`: temporary isolated exercise or project work; never grants access to Academy internals.

## Content model

### Hierarchy

```text
Level -> Module -> Unit -> Lesson -> Concept -> Exercise -> Quiz -> Project -> Assessment
```

Each lesson contains objectives, prerequisites, simple and technical explanations, mathematical context where relevant, why it matters professionally, setup/use walkthroughs, common mistakes, troubleshooting, guided and independent practice, hints, solutions, quiz, summary, and mastery criteria.

### Essential metadata

Every lesson, exercise, dataset, assessment, and project needs a stable ID, level, topic/skills, prerequisites, difficulty, estimated time, learning mode, and validation rules. Tool-dependent content must identify its required tool proficiency.

## Curriculum context

| Levels | Focus | Professional outcome |
| --- | --- | --- |
| 0-1 | Digital foundations and Python | Can set up a local project, write and debug Python, and use Git. |
| 2-3 | Mathematics and statistics | Can explain quantitative reasoning using real data context. |
| 4-6 | Analysis, visualization, and SQL | Can clean, query, explore, visualize, and communicate findings. |
| 7-10 | ML foundations through engineering | Can frame, train, evaluate, improve, and document models. |
| 11-14 | Time series, NLP, deep learning, modern AI | Can choose and evaluate specialized methods responsibly. |
| 15-16 | Data engineering and MLOps | Can build reproducible local data and ML systems. |
| 17-18 | Professional practice and portfolio | Can solve ambiguous cases and present credible portfolio evidence. |

The current catalog provides the map. Content work must next create complete, tested learning paths within each unit, beginning at Level 0 and Level 1.

## Practice and safety context

### Python practice

Start with the current constrained runner. Before expanding to normal Python features, implement a dedicated learner workspace, executable allowlist/environment, resource limits, process timeout, output limits, and explicit protection against Academy/database access. Verify with adversarial safety tests.

### SQL practice

Each SQL exercise must use a disposable copied SQLite database. Allow read/query exercises first. For schema/data-change exercises, reset from a known template after each run. The learner must never query the Academy progress database.

### Assessment integrity

- Hide solutions until the permitted review point.
- Record attempts, timing, hints, result, and evidence type.
- In exam mode, deny tutor answer generation and restrict feedback to permitted assessment rules.

## Mastery context

Mastery is a separate evidence model. Do not lift mastery because a page was opened, a lesson was marked complete, or a single easy question was answered.

Suggested evidence weights:

| Evidence | Example | Role |
| --- | --- | --- |
| Guided practice | Followed a Pandas walkthrough | Learning signal only; low weight |
| Independent exercise | Diagnosed a messy-data issue | Strong skill evidence |
| Debugging task | Fixed an incorrect SQL query | Strong diagnostic evidence |
| Assessment | Timed SQL and interpretation task | High-confidence evidence |
| Project artifact | Documented end-to-end analysis | Highest integration evidence |
| Spaced review | Correctly revisits earlier skill | Retention evidence |

Classifications remain configurable: 0-59 Needs review, 60-74 Developing, 75-89 Competent, 90-100 Strong. Recommendations should name the evidence and reason, not make unsupported claims.

## Delivery plan

### Workstream A - learning backbone (now)

1. Finish curriculum validation: prerequisite existence, no cycles, valid unit links, all content files present.
2. Add high-quality Level 0 and Level 1 lessons before expanding breadth.
3. Complete safe Python practice with structured grading and debugging exercises.
4. Build isolated SQLite practice and SQL curriculum entry path.

### Workstream B - practical data work

5. Build quizzes and practical assessments.
6. Add local datasets and their data dictionaries.
7. Add Jupyter templates and local setup validation.
8. Build beginner projects using the shipped datasets.

### Workstream C - adaptive learning and knowledge tools

9. Finish weighted mastery and weak-skill detection.
10. Add prerequisites, recommendations, spaced review, notes, and local search.
11. Preserve built-in learning support: explanations, progressive hints, feedback, notes, and recommendations without an AI-model dependency.

### Workstream D - advanced depth and professional outcomes

12. Populate validated content through Level 18.
13. Add intermediate/advanced projects, capstones, and career portfolio templates.
14. Run curriculum/content QA, offline simulation, accessibility polish, and new-learner validation.

## Definition of quality

For each release, verify four things:

1. **Technical correctness** - migrations, APIs, runners, and UI pass automated tests.
2. **Educational correctness** - answers, hints, code examples, SQL, prerequisites, and rubrics are reviewed and executable.
3. **Offline correctness** - core workflows run with no internet or local-model dependency.
4. **Learner clarity** - a new learner can see where they are, why the lesson matters, the next action, and how to recover when stuck.

## Immediate next build target

Complete the current Phase 2/3 boundary: validate the curriculum graph, expand the first complete beginner module, and harden the code-practice environment. Then move directly to Phase 4: isolated SQLite exercises. This order unlocks genuine Python + SQL competence before building superficial dashboards, AI features, or advanced content.
