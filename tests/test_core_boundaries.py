from __future__ import annotations

import pytest

from abbr2words import reset_expanders


@pytest.fixture(autouse=True)
def reset_shared_registries() -> None:
    reset_expanders()
