import os
import secrets
import shutil
from pathlib import Path

import pytest


@pytest.fixture
def client(tmp_path, monkeypatch):
    # Configure a temporary application secret
    monkeypatch.setenv(
        "MERIDIAN_SECRET_KEY",
        secrets.token_hex(32)
    )

    import app as meridian

    # Locate the original sample database
    project_root = Path(__file__).resolve().parents[1]
    source_db = project_root / "expenses.db"

    # Create an isolated database copy
    test_db = tmp_path / "test_expenses.db"
    shutil.copy2(source_db, test_db)

    # Redirect database access to the temporary copy
    monkeypatch.setattr(
        meridian,
        "DB",
        str(test_db)
    )

    # Enable Flask testing mode
    monkeypatch.setitem(
        meridian.app.config,
        "TESTING",
        True
    )

    # Create the Flask test client
    with meridian.app.test_client() as test_client:
        yield test_client