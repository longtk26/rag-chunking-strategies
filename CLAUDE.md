# CLAUDE.md

A learning project for RAG chunking strategies. Each strategy gets a dataset built to stress it. Gold evidence is located by character offset, so any chunker can be scored the same way: do the retrieved chunks contain the evidence? The owner implements the strategies by hand, with LangChain, to learn both the mechanisms and the framework.

## Layout

| Path | What |
|---|---|
| `scripts/prepare/` | One converter per dataset (`NN_*.py`) plus `common.py`. `make data` builds `datasets/large/` |
| `scripts/validate_datasets.py` | Dataset checker (stdlib, Python 3.9+) |
| `datasets/toy/` | Hand-written datasets (committed) |
| `datasets/large/`, `data/raw/` | Generated datasets and the original downloads (gitignored; `data/raw/README.md` indexes them) |
| `be/` | FastAPI API: chunking strategies, retrievers, the evaluator, runs saved to Postgres, and the CLI (`be/scripts/eval.py`) |
| `fe/` | Next.js 16 results UI |
| `docs/chunking-guide.md` | The strategy pattern, the chunk contract, and how to build each strategy with LangChain |
| `docs/evaluation.md` | How to run evaluations and how to tell a result is OK |
| `docs/reading-results.md` | What each metric, the retriever and k mean; how to choose a strategy from the results |
| `.agents/skills/` | Project skills: `fastapi-skills` (backend) and `nextjs-skills` (frontend) |

## Commands

```bash
make be                # Postgres (:5434) + migrations + API on :8000 (fastapi dev: reloads on save)
make fe                # the UI on http://localhost:3100
make be-install        # be/.venv via uv (Python 3.12) + dependencies
make fe-install        # pnpm install in fe/
make fe-check          # typecheck + lint the UI
make data MAX=2000     # rebuild datasets/large (downloads to data/raw)
make validate          # check every dataset
make help              # every root target

cd be
make test [k=recursive]    # unit + contract tests
make lint / make fmt       # ruff
make sanity                # 5 checks that the evaluator itself is right
make eval D=large/02_recursive S=fixed_size P='size=500 overlap=50' [R=bm25 K=5 N=300]
make sweep D=... S=... G='size=200,500,1000 overlap=0,50'
make newmg name="..." / make mghead    # Alembic
```

Use `pnpm` / `pnpx` only, never `npm`, `npx` or `yarn`. Use `uv` for Python in the repo root and `be/.venv` in `be/`.

## Rules

- **Read the project skills first.** Read `.agents/skills/fastapi-skills/SKILL.md` before backend work and `.agents/skills/nextjs-skills/SKILL.md` before frontend work. Claude Code doesn't load them automatically.
- **The owner writes the strategies.** The nine stubs in `be/src/modules/chunking/infrastructure/strategies/` (recursive, sentence, markdown_header, semantic, code_ast, table, parent_child, proposition, contextual) are the learning exercise. Explain, review and hint, but don't implement one unless asked. `fixed_size.py` is the reference implementation.
- **The chunk contract.** `chunk()` returns chunks in reading order, with `index` 0..n-1:
  - `start` and `end` are the span the chunk was cut from;
  - `context_start` and `context_end` are the span returned to the LLM (bigger for windows and parents);
  - `text` equals `doc.text[start:end]` unless the class sets `rewrites_text = True`;
  - the spans must cover at least 95% of the document's non-space characters.

  `validate_chunks()` enforces all of this, and an evaluation run fails on a violation. Use `to_chunks()` in `langchain_adapter.py` to turn LangChain output into chunks with correct offsets.
- **Strategy wiring.** A strategy is a class decorated with `@register`, with `name`, `title`, `summary`, `target_dataset`, and a `Params` pydantic model (`extra="forbid"`). The UI builds its settings form from `Params`' JSON schema. `is_implemented()` is cached per process: the reload from `fastapi dev` clears it.
- **Fair comparisons.** Compare strategies on the same questions: same dataset, seed (13), `max_questions`, retriever and k. Compare at a similar *actual* chunk size (`chunks.text_chars_mean`) and `retrieved_chars`, not similar settings. In document scope, keep k well below chunks per document (07_tabular saturates at k=5). Call a difference real only when the paired bootstrap CI of B − A excludes 0. The baselines are fixed-size 500/50, BM25, k=5, 300 questions (runs 3–12, table in `docs/evaluation.md`).
- **Backend conventions** (the fastapi skill):
  - modules are hexagonal: `ports/`, `usecases/`, `infrastructure/`, `presenter/`;
  - dependency injection goes through `Annotated[..., Depends()]` aliases named `*Dep`;
  - `@Transactional` wraps writes;
  - every error has the shape `{ "error": { "code", "message", "details" } }`, raised as a `BaseException` subclass with an `ErrorCode`;
  - SQLModel models change only through Alembic migrations.
- **Frontend conventions** (the nextjs skill):
  - the browser calls only `NEXT_PUBLIC_API_BASE_URL`, through `src/lib/api-client.ts`;
  - server data goes through React Query hooks with query-key factories;
  - client UI state goes in Zustand (`devtools`, atomic selectors);
  - forms use React Hook Form + Zod;
  - shadcn components come from `pnpx shadcn@latest add`, built on Base UI: use `render={<Link/>}` with `nativeButton={false}` on Buttons. Never edit `src/components/ui/`;
  - colours come only from the tokens in `src/app/globals.css`;
  - standalone types take a `T` prefix (props types don't), `type` over `interface`, no `import * as React`.
- **Next.js 16 has breaking changes.** Check `fe/node_modules/next/dist/docs/` before using a Next.js API. Cache Components is on: views that read `useParams` / `useSearchParams` / `usePathname` sit inside `<Suspense>`.
- **The API contract.** When an endpoint changes in `be/`, update `fe/src/types/api.ts` and the feature's `api/` function together.
- **Docs.** When a strategy, metric or endpoint changes, update `docs/chunking-guide.md`, `docs/evaluation.md` or `docs/reading-results.md`.

## Machine and services

- 16 GB machine: check `memory_pressure -Q` before heavy jobs and run one at a time (dense indexing of a large dataset, `next build`, LLM strategies).
- Ports: API 8000, UI 3100 (the API allows CORS only from 3100), Postgres 5434 (container `rag-chunking-db`). Port 3000 and the Postgres on 5432 belong to other projects: never use or touch them.
- The LLM strategies (proposition, contextual) call Claude (`claude-opus-5-5`, effort low). Responses are cached on disk in `be/.cache/llm`. A run spends API credits, so confirm with the owner before running one on a large dataset. Credentials come from `ANTHROPIC_API_KEY` or an `ant` profile, never from `.env`.

## Git conventions

- **Conventional Commits:** `<type>(<scope>): <summary>`
  - Types: `feat`, `fix`, `refactor`, `style`, `docs`, `test`, `chore`, `build`, `ci`, `perf`.
  - Scopes: `data`, `be`, `fe`, `chunking`, `eval`, `docs`, `skills`.
  - The summary is imperative, lowercase, with no period, and at most 72 characters. Example: `feat(chunking): implement the recursive strategy with langchain`.
  - Add a body when the why isn't obvious: what changed and why, wrapped at 72 characters.
- **No watermark.** Commit messages and PR descriptions have no `Co-Authored-By: Claude …` trailer, no "Generated with Claude Code" line, and no emoji signature or other AI attribution.
- One logical change per commit. Before committing, run `make lint` and `make test` (in `be/`) and `make fe-check`.
- Never commit secrets or generated data: `.env*` (except `.env.example` / `.env.ex`), `*.pem`, `data/raw/*`, `datasets/large/`, `be/.cache/`.
- `main` is the default branch. Commit and push only when asked.
