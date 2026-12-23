# Repolyzer specification

Status: agreed scope for v1, nothing built yet. Last updated 2026-12-23.

## 1. What it does

A user pastes a public GitHub URL and gets an interactive map of that codebase: its modules, API endpoints, data models and functions, and how they connect. Later, the same data answers questions about the code with file and line citations.

It should answer these at a glance or in a few clicks:

- What are the main parts of this repo, and which depend on which?
- What endpoints exist, and what code runs when one is called?
- What are the data models, and how are they related?
- Who calls this function, and what could break if I change it?

### In scope for v1

- Public GitHub repositories
- Python code
- Endpoint detection for Django, Django REST Framework, FastAPI and Flask
- Data model detection for the Django ORM and SQLAlchemy

A repo with no Python still gets its file and language breakdown, plus a clear message that the map needs Python.

### Out of scope for v1

Private repos, other languages, editing code, pull request analysis, team accounts, and automatic re-analysis on push. Section 10 says what would justify adding some of these.

## 2. User flow

1. The user signs up or logs in, then pastes a URL on the dashboard.
2. The URL is checked. Bad URLs, private or missing repos, and oversized repos get a specific error message.
3. The repo page shows progress by stage: downloading, parsing, connecting, done.
4. The page opens on the overview, with tabs for Map, API and Data models.
5. Hovering shows a summary and highlights connections. Clicking opens the detail panel with source code.
6. The user can re-analyse to pick up new commits, edit the name or description, or delete the repo.

Each user sees only their own repositories.

## 3. Screens

### Overview

Counts of files, lines, modules, endpoints and models; language breakdown; external packages used; the most connected modules; files that could not be parsed. It also shows the analysed commit and date.

### Map

The main screen. It starts with top-level packages only, and the user expands a package to see its modules, then a module to see its classes and functions. Starting collapsed keeps large repos readable.

- Boxes are packages, modules, classes and functions. Colour shows the kind, size shows how connected it is.
- Lines are imports between modules, and calls or inheritance between functions and classes. Thicker lines mean more connections.
- Filters turn each kind of box and line on or off.

### API

A list of endpoints with method, path and handler, searchable and grouped by path prefix. Selecting one draws its request flow from left to right:

`POST /register` → `RegisterView.post` → `create_user` → `User` model

### Data models

An entity diagram. Each model shows its fields and types, and lines show foreign key, one-to-one and many-to-many relations. Selecting a model lists the functions and endpoints that use it.

### What hovering and clicking show

| Item | Hover | Click (detail panel) |
|---|---|---|
| Package | Module count, main contents, packages it uses and is used by | Same, as full lists |
| Module | Path, first docstring line, its classes and functions, import counts | Full contents, imports, imported by |
| Function or method | Signature, first docstring line, caller and callee counts | Source, callers, callees, endpoints that reach it |
| Endpoint | Method, path, handler | Request flow and models touched |
| Model | Fields, relation count | Fields, relations, code that uses it |

Hovering also highlights direct connections and dims everything else. Clicking keeps that highlight in place. Everything shown on hover is also available by click, so touch and keyboard users miss nothing.

### Features on every screen

- **Search:** jump to any file, function, class, model or endpoint by name.
- **Impact view:** from any function, class or model, show everything that depends on it, up to 3 steps away.
- **Open on GitHub:** every source view links to the exact lines at the analysed commit.
- **Shareable state:** the selected tab and item are in the URL, so back and refresh work.

## 4. Technology choices

| Need | Choice | Why |
|---|---|---|
| Web app | Django 5.2 LTS, templates | Matches the course; auth, ORM and forms are built in; supports Python 3.14 |
| Database | SQLite, then PostgreSQL at deployment | No setup while learning; PostgreSQL later adds full-text and vector search |
| Parsing | Python's built-in `ast` | Exact line numbers, no dependency |
| Graph drawing | Cytoscape.js with the `fcose` and `dagre` layouts | Handles nested boxes, hover and highlighting without a frontend build step |
| Page behaviour | Plain JavaScript modules | One interactive page does not justify a framework |
| Background work | A Django management command that polls the database | Analysis is too slow for a web request, and one worker needs no message broker |
| GitHub download | `requests` and the GitHub tarball API | One download, no git process or hooks |
| Tests and linting | Django test runner, `ruff` | Built in, and one tool for lint and format |

`fcose` suits the map because it supports nested boxes. `dagre` suits request flow because it lays out left to right.

### Deferred, and what would justify them

| Technology | Add it when |
|---|---|
| Celery + Redis | One worker cannot keep up, or jobs need scheduling |
| Neo4j | PostgreSQL traversal is measurably too slow |
| Qdrant | `pgvector` is measurably too slow |
| Django REST Framework | A client other than our own pages needs the API |
| Next.js / React | Plain JavaScript becomes hard to maintain |
| Tree-sitter | A second language is added |
| LangGraph | Q&A needs multi-step planning that a simple function cannot express |

## 5. Architecture

```mermaid
flowchart LR
    U[Browser] --> W[Django web app]
    W --> DB[(Database)]
    K[Worker] --> DB
    K --> GH[GitHub API]
    K --> CG[codegraph parser]
```

The web app creates a pending analysis and reads finished results. The worker does the slow work. They communicate only through the database.

### Project layout

```text
config/          settings, root URLs
accounts/        sign-up; login and logout use Django's built-in views
repositories/    Repository model, add/edit/delete, dashboard
analysis/        analysis and graph models, GitHub download, worker, map pages, JSON views
codegraph/       pure Python parser: files in, symbols and edges out
templates/
static/          CSS, JavaScript, vendored Cytoscape files
```

`codegraph` must not import Django. That keeps the hardest part of the project testable with small sample files and no database.

## 6. Data model

**Repository**: `owner` (user), `name`, `github_url`, `description`, `created_at`
- The URL is stored in one normal form, and `(owner, github_url)` is unique.
- Name and description are editable. The URL is not, because changing it would make the analysis wrong.

**Analysis**: `repository`, `status` (pending, running, done, failed), `stage`, `commit_sha`, `error`, `summary` (JSON for the overview), `created_at`, `started_at`, `finished_at`
- Re-analysing creates a new row. The old one is deleted only after the new one succeeds, so a failed run never loses a working map.
- A repository can have only one pending or running analysis at a time.

**SourceFile**: `analysis`, `path`, `language`, `size`, `line_count`, `content`, `parse_error`
- `content` is stored for Python files only. Deleting a repository removes everything with it.

**Symbol**: `analysis`, `file`, `parent`, `kind` (module, class, function, method, model, endpoint), `name`, `qualified_name`, `signature`, `docstring`, `start_line`, `end_line`, `details` (JSON)
- `details` holds data specific to a kind, such as model fields or an endpoint's method and path.
- Packages are derived from module paths and are not stored.

**Edge**: `analysis`, `source`, `target`, `kind` (imports, calls, inherits, routes_to, uses_model, relates_to), `line`, `details` (JSON)
- Indexed on `(source, kind)` and `(target, kind)` so both directions are fast.

## 7. Analysis pipeline

1. **Check.** Extract owner and repo name from the URL, then ask the GitHub API for its size and latest commit.
2. **Download.** Stream the tarball for that commit to a temporary file, stopping at the size limit.
3. **Read.** Read files straight from the archive without extracting it. Skip links, binaries, oversized files, and folders such as `node_modules`, `venv`, `dist` and `migrations`.
4. **Parse.** Build modules, classes, functions and imports from each Python file. A file that fails is recorded and the rest continue.
5. **Connect.** Resolve imports, calls, inheritance and model use across files.
6. **Detect frameworks.** Find endpoints and data models.
7. **Save.** Write everything in one transaction, then mark the analysis done.

### How calls are resolved

Python calls cannot always be known without running the code. Repolyzer resolves:

- names defined in the same file or imported from the repo
- `self.method()`, including methods inherited from classes in the repo
- `module.function()` and `ClassName.method()`
- `x.method()` when `x = ClassName()` appears in the same function

Anything else is counted as unresolved and not drawn. **A missing line is acceptable; a wrong line is not.** The detail panel shows the unresolved count so users know the picture may be incomplete.

### Framework detection

- **Django:** `path` and `re_path`, nested `include`, function and class-based views
- **DRF:** router registrations, standard viewset actions, `@action`, `@api_view`
- **FastAPI and Flask:** route decorators, with router and blueprint prefixes
- **Models:** Django `models.Model` subclasses and SQLAlchemy declarative classes, with fields and relations

Routes built dynamically, such as in a loop, are not detected.

### Starting limits

These live in settings and should be adjusted after trying real repos.

| Limit | Value |
|---|---|
| Archive download | 50 MB |
| Single file | 512 KB |
| Python files per repo | 3,000 |
| Boxes drawn at once | 300 |

### Worker behaviour

- One worker process runs one analysis at a time.
- Failures store a readable message for the user and log the full traceback.
- On start, the worker marks any analysis left as running as failed, which covers crashes. The user can then retry.

## 8. JSON endpoints

All are read-only, require login, and return 404 for a repository the user does not own.

| Path under `/repos/<id>/` | Returns |
|---|---|
| `status.json` | Analysis status and stage |
| `map.json` | Packages, modules, import edges and hover data |
| `modules/<symbol_id>.json` | Classes and functions in a module, with their edges |
| `symbols/<symbol_id>.json` | Detail panel data, including source |
| `symbols/<symbol_id>/trace.json?direction=out` | Connected symbols, step by step |
| `models.json` | Data models and relations |
| `search.json?q=` | Matching symbols and files |

`trace.json` serves two features: `out` from an endpoint is the request flow, and `in` from any symbol is the impact view. It is limited by depth and handles cycles.

## 9. Security

- **Never run, import or install code from an analysed repo.** Only parse it as text.
- Build GitHub URLs from the validated owner and name. Never fetch the URL the user typed.
- Read archives without extracting them, and enforce size limits while downloading.
- Look up every repository through its owner, so another user's repo returns 404.
- Treat repo content as untrusted when displaying it: rely on template escaping, and use `textContent` in JavaScript, not `innerHTML`.
- Keep the secret key and GitHub token in environment variables. The token is optional and only raises the API rate limit.

## 10. Milestones

Each milestone ends with something that works and has tests.

### M0: Django foundation

Git repository, project setup, sign-up, login, logout, and adding, viewing, editing and deleting repositories.

**Done when** two users can each manage their own repos, and tests prove neither can see or change the other's.

### M1: Fetching

Analysis model, worker, GitHub download, file listing, progress display and the first version of the overview.

**Done when** pasting a real repo shows its files and languages, and tests cover bad URLs, missing repos, oversized repos and a crashed worker.

### M2: Code graph

The `codegraph` package: symbols, imports, calls and inheritance, saved to the database.

**Done when** a small sample repo produces exactly the expected symbols and edges, and 50 randomly chosen edges from a real repo are all correct when checked by hand.

### M3: Map

The interactive map with expanding, hovering, detail panel, filters, search and impact view.

**Done when** a repo of about 500 Python files opens in under 2 seconds locally, and hovering responds with no visible delay.

### M4: API and data models

Django and DRF first, then FastAPI, Flask and SQLAlchemy. Adds the API and Data models tabs.

**Done when** the endpoints and models found in one real repo per framework match a hand-made list, apart from documented limits.

### M5: Deployment

PostgreSQL, production settings, web and worker processes, error logging, backups and a README with a demo.

**Done when** a new visitor can sign up and analyse a repo on the public site.

### M6: Questions and answers

Ask a question and get an answer with file and line citations that link to the map. Code is split by function and class, using the symbols from M2. Retrieval combines keyword search, vector search (`pgvector`) and graph neighbours. If the retrieved code does not answer the question, the reply says so.

**Done when** every citation points to real lines that were part of the retrieved code. The model and embedding provider are chosen at the start of this milestone.

### M7: Evaluation

Answers the research question: does adding graph retrieval improve codebase Q&A over vector search alone?

- Compare three setups: vector only, vector plus keyword, and vector plus keyword plus graph.
- Use a fixed set of questions with known answers on repos pinned to a commit, including multi-hop questions.
- Measure Recall@K, MRR, answer correctness, citation accuracy, latency and cost.

PostgreSQL's built-in text ranking is not BM25. If the write-up claims BM25, use an actual BM25 implementation.

### Later, if there is demand

JavaScript and TypeScript support, private repos through a GitHub App, comparing two commits, and exporting diagrams.

## 11. Changes from the original project context

- **The code graph moves ahead of Q&A.** The map needs it, and Q&A benefits from it. The original had basic RAG in phase 3 and the graph in phase 5.
- **The visual map is now the main product**, with Q&A built on top.
- **Celery, Redis, Neo4j, Qdrant, DRF, Next.js, Tree-sitter and LangGraph are deferred**, each with a condition for adding it (section 4).
