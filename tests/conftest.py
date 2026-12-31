from __future__ import annotations

from pathlib import Path

import pytest

from typewarp.compiler import compile_pack
from typewarp.pack import load_pack
from typewarp.phonetics import PhoneticEngine
from typewarp.shaping import Shaper

ROOT = Path(__file__).resolve().parents[1]
PACK = ROOT / "packs" / "ne"
DIST = ROOT / "dist" / "ne"


@pytest.fixture(scope="session")
def pack():
    return load_pack(PACK)


@pytest.fixture(scope="session")
def engine(pack):
    return PhoneticEngine(pack)


@pytest.fixture(scope="session")
def compiled_font(tmp_path_factory):
    return compile_pack(PACK, tmp_path_factory.mktemp("ne-font")).ttf_path


@pytest.fixture(scope="session")
def shaper(compiled_font):
    return Shaper(compiled_font)
