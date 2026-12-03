from typing import Annotated, Literal

from fastapi import APIRouter, BackgroundTasks, Query, Request, status

from src.configs import config
from src.libs.pagination import PageDto
from src.libs.rate_limit import limiter
from src.modules.evaluation.presenter.dtos import (
    CompareRunsResponseDto,
    CreateEvalRunRequestDto,
    EvalRunResponseDto,
    LeaderboardCellDto,
    QuestionDetailDto,
    QuestionResultDto,
)
from src.modules.evaluation.usecases import (
    CreateEvalRunUsecaseDep,
    DeleteEvalRunUsecaseDep,
    GetEvalRunsUsecaseDep,
    run_evaluation_in_new_session,
)

evaluation_router = APIRouter(prefix="/evaluations", tags=["evaluations"])

Outcome = Literal["hit", "miss", "partial", "complete", "unanswerable"]
Sort = Literal["recall_asc", "recall_desc", "rank_asc", "id"]


@evaluation_router.post("", response_model=EvalRunResponseDto, status_code=status.HTTP_202_ACCEPTED)
@limiter.limit(config.rate_limit_heavy)
async def create_run(
    request: Request, body: CreateEvalRunRequestDto, background: BackgroundTasks, usecase: CreateEvalRunUsecaseDep
):
    """Create a run and execute it in the background; poll GET /evaluations/{id}."""
    run = await usecase.execute(body)
    background.add_task(run_evaluation_in_new_session, run.id)
    return run


@evaluation_router.get("", response_model=PageDto[EvalRunResponseDto])
async def list_runs(
    usecase: GetEvalRunsUsecaseDep,
    dataset: Annotated[str | None, Query(max_length=100)] = None,
    strategy: Annotated[str | None, Query(max_length=50)] = None,
    status_: Annotated[str | None, Query(alias="status", max_length=20)] = None,
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
):
    return await usecase.list_runs(dataset, strategy, status_, offset, limit)


@evaluation_router.get("/leaderboard", response_model=list[LeaderboardCellDto])
async def leaderboard(
    usecase: GetEvalRunsUsecaseDep,
    retriever: Annotated[str | None, Query(max_length=20)] = None,
    k: Annotated[int | None, Query(ge=1, le=50)] = None,
):
    return await usecase.leaderboard(retriever, k)


@evaluation_router.get("/compare", response_model=CompareRunsResponseDto)
async def compare_runs(usecase: GetEvalRunsUsecaseDep, ids: Annotated[str, Query(pattern=r"^\d+,\d+$")]):
    return await usecase.compare([int(x) for x in ids.split(",")])


@evaluation_router.get("/{run_id}", response_model=EvalRunResponseDto)
async def get_run(run_id: int, usecase: GetEvalRunsUsecaseDep):
    return await usecase.get(run_id)


@evaluation_router.get("/{run_id}/questions", response_model=PageDto[QuestionResultDto])
async def list_question_results(
    run_id: int,
    usecase: GetEvalRunsUsecaseDep,
    type: Annotated[str | None, Query(max_length=20)] = None,
    outcome: Outcome | None = None,
    sort: Sort = "recall_asc",
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
):
    return await usecase.results(run_id, type, outcome, sort, offset, limit)


@evaluation_router.get("/{run_id}/questions/{question_id}", response_model=QuestionDetailDto)
async def get_question_result(run_id: int, question_id: str, usecase: GetEvalRunsUsecaseDep):
    return await usecase.question(run_id, question_id)


@evaluation_router.delete("/{run_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_run(run_id: int, usecase: DeleteEvalRunUsecaseDep):
    await usecase.execute(run_id)
