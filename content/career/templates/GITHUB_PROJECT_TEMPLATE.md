# GitHub project setup template

Use this as a local checklist before publishing a repository.

1. Create a focused repository name such as `sales-kpi-analysis`.
2. Add a README using the Academy README template.
3. Keep source code, data notes, notebooks, and outputs in predictable folders.
4. Add `.gitignore` before committing generated files, environments, secrets, and local data copies.
5. Document how data was obtained and whether it may be shared; do not upload restricted data.
6. Make one small, descriptive commit at a time. Review changed files before every commit.
7. Test the documented setup from a clean local folder where practical.
8. Publish only after the repository contains no passwords, tokens, personal information, or absolute local paths.

Suggested structure:

```text
project-name/
  README.md
  data/README.md
  notebooks/
  src/
  outputs/
  requirements.txt
  .gitignore
```
