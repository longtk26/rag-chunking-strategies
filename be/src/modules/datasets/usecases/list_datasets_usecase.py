from typing import Annotated

from fastapi import Depends

from src.modules.datasets.infrastructure.persistence import IDatasetRepoDep
from src.modules.datasets.presenter.dtos import DatasetResponseDto


class ListDatasetsUsecase:
    def __init__(self, dataset_repo: IDatasetRepoDep):
        self.dataset_repo = dataset_repo

    async def execute(self) -> list[DatasetResponseDto]:
        return [DatasetResponseDto.from_entity(d) for d in self.dataset_repo.list_all()]


ListDatasetsUsecaseDep = Annotated[ListDatasetsUsecase, Depends(ListDatasetsUsecase)]
