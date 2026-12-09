from __future__ import annotations

import pytest

from etl.settings import load_config


def test_load_config_rejects_unknown_env(project_root) -> None:
    with pytest.raises(ValueError, match="environment"):
        load_config("staging", root=project_root)


def test_dev_and_prod_use_separate_lakes(project_root) -> None:
    dev = load_config("dev", root=project_root)
    prod = load_config("prod", root=project_root)
    assert "dev" in str(dev.lake_root)
    assert "prod" in str(prod.lake_root)
    assert dev.lake_root != prod.lake_root
