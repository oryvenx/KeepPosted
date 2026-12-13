from __future__ import annotations

import pytest
from pydantic import ValidationError

from src.config import Settings


def test_missing_setting_does_not_reveal_the_others(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GROQ_API_KEY", "my-secret")
    monkeypatch.delenv("GROQ_MODEL", raising=False)

    with pytest.raises(ValidationError) as error:
        Settings(_env_file=None)

    assert "groq_model" in str(error.value)
    assert "my-secret" not in str(error.value)
