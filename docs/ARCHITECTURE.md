# Architecture decisions

Phase 1 uses Python's standard library (`http.server`, `sqlite3`, and `unittest`) instead of a framework. That keeps first installation small and proves the core platform works without a package download or network connection. The boundary is intentional: a future FastAPI frontend/API migration can preserve the SQLite schema, JSON content, and service layer.

Course material is structured in `content/curriculum/catalog.json` and `content/curriculum/curriculum.json`; lesson text lives in individual Markdown files. The catalog holds the complete level -> module -> unit hierarchy, while lesson metadata points to its unit. SQLite stores the catalogue after import plus learner-specific state, making content editable and progress persistent. Schema migrations are versioned through `schema_migrations`.

The first content slice is purposely small and high-quality: three progressive starter lessons and the complete 11-level curriculum map. This prevents a false impression that unimplemented later material is ready.
