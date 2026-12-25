import os
import subprocess
import sys

import pytest


@pytest.mark.parametrize("secret", ["", "cambia-este-secreto", "a" * 31])
def test_la_app_no_arranca_con_un_secreto_de_ejemplo_o_corto(secret):
    result = subprocess.run(
        [sys.executable, "-c", "import app.main"],
        env={**os.environ, "SESSION_SECRET": secret},
        capture_output=True,
        text=True,
    )

    assert result.returncode != 0
    assert "SESSION_SECRET debe tener al menos 32 caracteres" in result.stderr
