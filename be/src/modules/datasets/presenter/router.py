from typing import Annotated

from fastapi import APIRouter, Path, Query

from src.libs.pagination import PageDto
from src.modules.datasets.presenter.dtos import (
    DatasetResponseDto,
    DocumentResponseDto,
    DocumentSummaryDto,
    QuestionResponseDto,
)
from src.modules.datasets.usecases import GetDatasetUsecaseDep, ListDatasetsUsecaseDep

dataset_router = APIRouter(prefix="/datasets", tags=["datasets"])

# A dataset key has a slash ("large/01_fixed_size"), so routes take tier and name separately.
Tier = Annotated[str, Path(pattern="^(toy|large)$")]
Name = Annotated[str, Path(pattern=r"^[0-9]{2}_[a-z_]+$")]


@dataset_router.get("", response_model=list[DatasetResponseDto])
async def list_datasets(usecase: ListDatasetsUsecaseDep):
    return await usecase.execute()


@dataset_router.get("/{tier}/{name}", response_model=DatasetResponseDto)
async def get_dataset(tier: Tier, name: Name, usecase: GetDatasetUsecaseDep):
    return await usecase.meta(f"{tier}/{name}")


@dataset_router.get("/{tier}/{name}/documents", response_model=PageDto[DocumentSummaryDto])
async def list_documents(
    tier: Tier,
    name: Name,
    usecase: GetDatasetUsecaseDep,
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=500)] = 50,
    q: Annotated[str, Query(max_length=200)] = "",
):
    return await usecase.documents(f"{tier}/{name}", offset, limit, q)


@dataset_router.get("/{tier}/{name}/documents/{doc_id:path}", response_model=DocumentResponseDto)
async def get_document(tier: Tier, name: Name, doc_id: str, usecase: GetDatasetUsecaseDep):
    return await usecase.document(f"{tier}/{name}", doc_id)


@dataset_router.get("/{tier}/{name}/questions", response_model=PageDto[QuestionResponseDto])
async def list_questions(
    tier: Tier,
    name: Name,
    usecase: GetDatasetUsecaseDep,
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=500)] = 50,
    type: Annotated[str | None, Query(max_length=20)] = None,
):
    return await usecase.questions(f"{tier}/{name}", offset, limit, type)
