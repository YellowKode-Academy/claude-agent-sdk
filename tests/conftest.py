import sys
from pathlib import Path

import pytest

RAIZ_COMPANION = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ_COMPANION))
sys.path.insert(0, str(RAIZ_COMPANION / "tests"))


@pytest.fixture
def raiz() -> Path:
    return RAIZ_COMPANION / "repo_exemplo"


@pytest.fixture
def gabarito_path() -> Path:
    return RAIZ_COMPANION / "gabarito" / "achados.json"
