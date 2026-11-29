import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]
PROJECT_ROOT = BASE_DIR.parent

DATASET_PATH = Path(
    os.getenv(
        "SUPPLYCHAIN_DATASET_PATH",
        PROJECT_ROOT / "datasets" / "DataCoSupplyChainDataset.csv",
    )
)

DATASET_ENCODING = os.getenv("SUPPLYCHAIN_DATASET_ENCODING", "latin-1")

DEFAULT_PAGE_SIZE = 25
MAX_PAGE_SIZE = 200
