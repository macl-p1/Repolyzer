# Repolyzer

Paste a public GitHub URL, get an interactive map of the codebase: modules, endpoints, data models, functions and how they connect. Q&A with citations comes later.

[SPEC.md](SPEC.md) is the source of truth for scope, data model and milestones. Read the relevant section before starting a feature. If a change contradicts it, raise that first, then update the spec with the code.

## Current state

Milestone: **M0, Django foundation** (not started). Update this line when a milestone is finished.

## Stack

Python 3.14, Django 5.2 LTS, SQLite (PostgreSQL from M5), Django templates, plain JavaScript modules, Cytoscape.js. There is no Node and no frontend build step; JavaScript libraries are vendored in `static/vendor/`.

## Commands

These apply once M0 has created the project. Run them inside the virtual environment (`source .venv/bin/activate`).

```bash
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
python manage.py run_worker      # from M1; analyses stay pending without it
python manage.py test
ruff check . && ruff format .
```

## Layout

- `config/`: settings, root URLs
- `accounts/`: sign-up
- `repositories/`: Repository model, add/edit/delete, dashboard
- `analysis/`: analysis and graph models, GitHub download, worker, map pages, JSON views
- `codegraph/`: pure Python parser

## Rules that must hold

- **Never run, import or install code from an analysed repo.** Parse it as text only.
- **Never draw a guessed connection.** If a call cannot be resolved, count it as unresolved.
- **`codegraph/` never imports Django.** It takes files and returns dataclasses; `analysis/` saves them.
- **Look up repositories through their owner**, e.g. `get_object_or_404(Repository, pk=pk, owner=request.user)`. Every new view needs a test that another user gets a 404.
- **No slow work in a web request.** Downloading and parsing belong to the worker.
- **Repo content is untrusted.** No `|safe` in templates and no `innerHTML` in JavaScript for it.
- **One bad file must not fail an analysis.** Record the error and continue.

## Conventions

- Prefer what Django provides (auth views, ModelForms, generic views, constraints) over custom code.
- Do not add a dependency, service or abstraction without a present need. SPEC.md section 4 lists deferred tools and when each is justified.
- Keep views thin: queries go in `analysis/queries.py`, pipeline steps in `analysis/pipeline.py`.
- Put size and count limits in settings, not inline.
- Watch for N+1 queries; use `select_related` and `prefetch_related`, and `bulk_create` when saving graphs.
- Keep secrets in environment variables, and list each one in `.env.example`.

## Testing

- Test `codegraph` with small sample files and exact expected symbols and edges. Add a sample for each new pattern or bug.
- Mock GitHub in tests; they must pass offline.
- Before calling work done, run the tests and `ruff`. For interface changes, check the page in a browser too.

## Working with the developer

The developer is learning Django through this project (lesson 24 of 30 as of December 2026) and writes most of the code, especially the backend. Claude is teacher and reviewer.

- Do not write the implementation unless asked. Put numbered `TODO` comments in the files: what to write, why, where the data comes from and goes next, and a hint.
- Give one step at a time, with a way to check it works. Review the developer's code before moving on.
- When something breaks, help them debug it: ask what they expected and saw, point to the traceback line or a `print`/`breakpoint()` to try, and let them find the fix.
- Explain each new Django concept in a sentence or two, and trace how a request flows through the files involved.
- The goal is that they can follow the data flow and debug alone by the end.
