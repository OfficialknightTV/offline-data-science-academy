# Portfolio: write an inspectable local case study

A useful portfolio project lets a reviewer see what question you addressed, what evidence you used, what you did, what happened, and where the result stops. A polished title or a tool list cannot substitute for that trail.

## Build from the local templates

Start with `content/career/templates/README_TEMPLATE.md` and `content/career/templates/CASE_STUDY_TEMPLATE.md`. Keep the README close to the work: identify the decision question, data source or synthetic status, permissions, method, results, limits, and the minimum local steps to reproduce it. The case study should make the evidence and recommendation readable without claiming that a local exercise is a client engagement or a deployment.

Before sharing, remove secrets, private data, identifying names, local machine paths, and material you do not have permission to redistribute. A repository can document a project without publishing its source data.

## Check a documentation bundle

This small check counts supplied documentation fields. It does not open files, verify claims, or authorize publishing.

```python
required_sections = 7
documented_sections = 6
if documented_sections == required_sections:
    print('readme-ready')
else:
    print('readme-gap')
```

The seven sections can be: question, data note, method, results, limitation, reproduce steps, and sharing boundary. When the count is complete, read each section again: a section exists only if it contains a specific, evidence-matched statement.

## Workflow: turn a project into a case study

1. Choose one saved local project with a question and artifacts you can inspect.
2. Complete the README template with the dataset status, key checks, method, result, and limitation.
3. Use the case-study template to distinguish observations from interpretations and recommendations.
4. Add repeatable local instructions; say what software and inputs a reviewer needs.
5. Run the work again if possible and record the exact evidence you actually have.
6. Apply a sharing review: permission, privacy, secrets, source restrictions, and honest scope.

Do not replace a missing result with a promise, or a missing permission with a disclaimer. Keep the bundle local until it is safe and appropriate to share.

## Your turn

Set `documented_sections` to 7 and predict the output. Draft a README for one local project using the template, then underline one limitation and one fact a reviewer could reproduce. Name one item you must check before any learner-controlled publication.

## Review a complete brief and its artifacts
Save your independent kit brief before reading examples/briefs-and-review.md. Example A traces six accepted records to 515.00 ZAR and explains exclusions and missing costs. Example B repeats the right total but makes an unsupported next-month planning recommendation. Example C has the expected headings but invents profit and demand growth.

Inspect each claim against source, policy, calculations, chart and issue log. For every criterion, cite an exact row/file/statement, explain the finding and propose a revision. Filenames, keywords, attractive writing or a successful command do not establish analytical quality. Example annotations are agent-authored; an actual human review must identify its real reviewer and limits.

Independent: place your package in a fresh folder and reproduce it using only its README. Save initial failures and revisions. For a portfolio/interview, state your actual role, synthetic data, executed steps, evidence and limits. Keep agent assistance distinct from independent professional experience and a classroom fixture distinct from a client result.
