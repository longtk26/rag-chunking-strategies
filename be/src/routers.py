from src.modules.chunking.presenter import chunking_router
from src.modules.datasets.presenter import dataset_router
from src.modules.evaluation.presenter import evaluation_router
from src.modules.health.presenter import health_router
from src.modules.retrieval.presenter import retrieval_router

API_PREFIX = "/api/v1"

all_router = [health_router, dataset_router, chunking_router, retrieval_router, evaluation_router]
