from __future__ import annotations

import os
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]

def local_aes_key() -> bytes | None:
    env = os.environ.get("FLI_AES_KEY")
    if env:
        return bytes.fromhex("".join(env.split()))
    return None

@pytest.fixture
def aes_key() -> bytes | None:
    return local_aes_key()
