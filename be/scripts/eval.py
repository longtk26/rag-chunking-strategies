"""Evaluation CLI. Same code path as the API; runs are saved to Postgres so
the UI shows them (pass --no-save to only print).

  python -m scripts.eval run   --dataset large/01_fixed_size --strategy fixed_size --params size=500 overlap=50
  python -m scripts.eval sweep --dataset large/01_fixed_size --strategy fixed_size \
      --grid size=200,500,1000 overlap=0,100
  python -m scripts.eval list
  python -m scripts.eval sanity        # check the evaluator before trusting any number

Params are key=value; values are parsed as JSON when possible (10, true, "x", [1,2]).
"""

import argparse
import asyncio
import itertools
import json
import sys

from src.libs.database import db_manager
from src.libs.exceptions import BaseException
from src.modules.chunking.infrastructure.strategies import ChunkingStrategyFactory
from src.modules.datasets.infrastructure.persistence import JsonlDatasetRepository
from src.modules.evaluation.infrastructure.persistence import EvalRunRepository
from src.modules.evaluation.presenter.dtos import CreateEvalRunRequestDto
from src.modules.evaluation.usecases.create_eval_run_usecase import CreateEvalRunUsecase
from src.modules.evaluation.usecases.evaluator import Evaluator
from src.modules.evaluation.usecases.run_evaluation_usecase import run_evaluation_in_new_session
from src.modules.retrieval.infrastructure.retrievers import RetrieverFactory
from src.modules.shared.domain.entities import EvalConfigEntity

COLS = ("recall", "precision", "iou", "complete", "mrr")


def parse_value(v: str):
    try:
        return json.loads(v)
    except json.JSONDecodeError:
        return v


def parse_params(items: list[str] | None) -> dict:
    out = {}
    for item in items or []:
        k, sep, v = item.partition("=")
        if not sep:
            sys.exit(f"bad param {item!r}: use key=value")
        out[k] = parse_value(v)
    return out


def evaluate(cfg: EvalConfigEntity, save: bool) -> dict:
    """Run one config; returns metrics. Saved runs go through the same use
    cases as the API (validation, transactions, background-style execution)."""
    if save:
        with db_manager.new_session() as session:
            dto = CreateEvalRunRequestDto(**cfg.model_dump())
            uc = CreateEvalRunUsecase(EvalRunRepository(session), JsonlDatasetRepository(), ChunkingStrategyFactory())
            run = asyncio.run(uc.execute(dto))
        run_evaluation_in_new_session(run.id)
        with db_manager.new_session() as session:
            done = EvalRunRepository(session).get(run.id)
        if done.error:
            raise SystemExit(f"run {run.id} failed: {done.error}")
        return done.metrics | {"run_id": run.id}
    repo = JsonlDatasetRepository()
    ds = repo.get(cfg.dataset)
    if ds is None:
        raise SystemExit(f"dataset {cfg.dataset!r} not found (did you run `make data` at the repo root?)")
    ev = Evaluator(
        ChunkingStrategyFactory().create(cfg.strategy, cfg.strategy_params),
        RetrieverFactory().create(cfg.retriever, cfg.seed),
    )
    metrics, _ = ev.run(cfg, ds, repo.documents(cfg.dataset), repo.questions(cfg.dataset))
    return metrics


def fmt_ci(o: dict, name: str) -> str:
    ci = o.get(f"{name}_ci")
    return f"{o[name]:.3f}" + (f" [{ci[0]:.3f}-{ci[1]:.3f}]" if ci else "")


def print_report(cfg: EvalConfigEntity, m: dict) -> None:
    o, c = m["overall"], m["chunks"]
    print(
        f"\n{cfg.dataset}  strategy={cfg.strategy} {json.dumps(cfg.strategy_params)}  "
        f"retriever={cfg.retriever} k={cfg.k}" + (f"  run_id={m['run_id']}" if "run_id" in m else "")
    )
    print(
        f"  questions {m['counts']['questions']} ({m['counts']['answerable']} answerable), "
        f"docs indexed {m['counts']['docs_indexed']}, scope={m['scope']}"
    )
    print(
        f"  chunks {c['count']} ({c['per_doc']}/doc), text chars mean {c['text_chars_mean']} "
        f"p95 {c['text_chars_p95']}, returned chars mean {c['returned_chars_mean']}"
    )
    for name in ("recall", "precision", "iou", "hit", "complete", "mrr"):
        print(f"  {name:<10}{fmt_ci(o, name)}")
    print(f"  retrieved chars/question {o['retrieved_chars']}")
    if m["by_type"]:
        print(
            "  by type:   " + "  ".join(f"{t}: recall {v['recall']:.3f} (n={v['n']})" for t, v in m["by_type"].items())
        )
    t = m["timings"]
    print(f"  time: chunk {t['chunk_s']}s, index {t['index_s']}s, search {t['search_ms_per_query']} ms/query")


def base_config(a) -> EvalConfigEntity:
    return EvalConfigEntity(
        dataset=a.dataset,
        strategy=a.strategy,
        strategy_params=parse_params(a.params),
        retriever=a.retriever,
        k=a.k,
        max_questions=a.max_questions or None,
        seed=a.seed,
        label=a.label,
    )


def cmd_run(a) -> None:
    cfg = base_config(a)
    print_report(cfg, evaluate(cfg, save=not a.no_save))


def cmd_sweep(a) -> None:
    grid = parse_params(a.grid)
    keys = list(grid)
    values = [str(v).split(",") if not isinstance(v, list) else v for v in grid.values()]
    rows = []
    for combo in itertools.product(*values):
        cfg = base_config(a)
        cfg.strategy_params |= {k: parse_value(str(v)) for k, v in zip(keys, combo, strict=True)}
        try:
            m = evaluate(cfg, save=not a.no_save)
        except (BaseException, SystemExit) as e:
            print(f"  skip {cfg.strategy_params}: {getattr(e, 'detail', e)}")
            continue
        rows.append((cfg.strategy_params, m))
        print(f"  done {cfg.strategy_params}: recall {m['overall']['recall']:.3f}")
    rows.sort(key=lambda r: -r[1]["overall"]["recall"])
    print(f"\n{'params':<45}" + "".join(f"{c:>11}" for c in COLS) + f"{'chunks':>9}{'ret.chars':>11}")
    for p, m in rows:
        o = m["overall"]
        print(
            f"{json.dumps({k: p[k] for k in keys}):<45}"
            + "".join(f"{o[c]:>11.3f}" for c in COLS)
            + f"{m['chunks']['count']:>9}{o['retrieved_chars']:>11.0f}"
        )


def cmd_list(a) -> None:
    with db_manager.new_session() as session:
        runs, total = EvalRunRepository(session).list_runs(limit=a.limit)
    print(f"{'id':>4} {'status':<10}{'dataset':<30}{'strategy':<16}{'ret':<7}{'k':>3}{'recall':>8}  params")
    for r in runs:
        rec = r.metrics.get("overall", {}).get("recall")
        print(
            f"{r.id:>4} {r.status:<10}{r.config.dataset:<30}{r.config.strategy:<16}{r.config.retriever:<7}"
            f"{r.config.k:>3}{(f'{rec:.3f}' if rec is not None else '-'):>8}  {json.dumps(r.config.strategy_params)}"
        )
    print(f"({len(runs)} of {total})")


def cmd_sanity(a) -> None:
    """Checks that must pass before any metric means anything. See docs/evaluation.md."""
    n = a.max_questions or 200
    checks: list[tuple[str, bool, str]] = []

    def run(ds, strategy, params=None, retriever="bm25", k=5):
        cfg = EvalConfigEntity(
            dataset=ds, strategy=strategy, strategy_params=params or {}, retriever=retriever, k=k, max_questions=n
        )
        return evaluate(cfg, save=False)["overall"]

    # 1. whole document + document scope: the only chunk holds all evidence
    o = run("large/04_document_structure", "whole_document", k=1)
    checks.append(
        (
            "whole_document, document scope: recall@1 == 1.0",
            o["recall"] == 1.0 and o["complete"] == 1.0,
            f"recall {o['recall']}, complete {o['complete']}",
        )
    )
    # 2. a real retriever beats random by a wide margin
    bm = run("large/01_fixed_size", "fixed_size", {"size": 500, "overlap": 50})
    rnd = run("large/01_fixed_size", "fixed_size", {"size": 500, "overlap": 50}, retriever="random")
    checks.append(
        (
            "bm25 recall > 3x random recall",
            bm["recall"] > 3 * rnd["recall"],
            f"bm25 {bm['recall']}, random {rnd['recall']}",
        )
    )
    # 3. same config twice -> identical numbers
    bm2 = run("large/01_fixed_size", "fixed_size", {"size": 500, "overlap": 50})
    checks.append(("deterministic: same config, same metrics", bm == bm2, f"{bm['recall']} vs {bm2['recall']}"))
    # 4. more chunks retrieved -> recall never drops
    r = [run("large/01_fixed_size", "fixed_size", {"size": 500, "overlap": 50}, k=k)["recall"] for k in (1, 3, 10)]
    checks.append(("recall@1 <= recall@3 <= recall@10", r[0] <= r[1] <= r[2], f"{r}"))
    # 5. bigger chunks -> higher recall, lower precision (the core trade-off)
    small = run("large/01_fixed_size", "fixed_size", {"size": 200, "overlap": 0})
    big = run("large/01_fixed_size", "fixed_size", {"size": 2000, "overlap": 0})
    checks.append(
        (
            "size 2000 vs 200: precision drops",
            big["precision"] < small["precision"],
            f"precision {small['precision']} -> {big['precision']}, recall {small['recall']} -> {big['recall']}",
        )
    )

    print()
    for name, ok, detail in checks:
        print(f"  {'PASS' if ok else 'FAIL'}  {name:<48} {detail}")
    failed = sum(not ok for _, ok, _ in checks)
    print(f"\n{len(checks) - failed}/{len(checks)} sanity checks passed")
    sys.exit(1 if failed else 0)


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)

    def common(sp, grid=False):
        sp.add_argument("--dataset", required=True, help="e.g. large/01_fixed_size or toy/01_fixed_size")
        sp.add_argument("--strategy", required=True)
        sp.add_argument("--params", nargs="*", help="key=value ...")
        if grid:
            sp.add_argument("--grid", nargs="+", required=True, help="key=v1,v2 ...")
        sp.add_argument("--retriever", default="bm25", choices=["bm25", "dense", "random"])
        sp.add_argument("--k", type=int, default=5)
        sp.add_argument("--max-questions", type=int, default=300, help="0 = all")
        sp.add_argument("--seed", type=int, default=13)
        sp.add_argument("--label", default="")
        sp.add_argument("--no-save", action="store_true", help="print only, don't store in Postgres")

    common(sub.add_parser("run", help="evaluate one config"))
    common(sub.add_parser("sweep", help="evaluate a grid of params"), grid=True)
    lp = sub.add_parser("list", help="recent runs")
    lp.add_argument("--limit", type=int, default=30)
    sp = sub.add_parser("sanity", help="check the evaluator itself")
    sp.add_argument("--max-questions", type=int, default=200)
    a = p.parse_args()
    try:
        {"run": cmd_run, "sweep": cmd_sweep, "list": cmd_list, "sanity": cmd_sanity}[a.cmd](a)
    except BaseException as e:
        sys.exit(f"error: {e.detail}" + (f"\n{json.dumps(e.details, indent=2)}" if e.details else ""))


if __name__ == "__main__":
    main()
