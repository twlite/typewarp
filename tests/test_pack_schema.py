from __future__ import annotations

from pathlib import Path

import pytest

from typewarp.errors import PackError
from typewarp.pack import load_pack
from typewarp.phonetics import PhoneticEngine

ROOT = Path(__file__).resolve().parents[1]
NE = ROOT / "packs" / "ne"


def _write_pack(tmp_path: Path, body: str) -> Path:
    pack_dir = tmp_path / "pack"
    pack_dir.mkdir()
    (pack_dir / "pack.yaml").write_text(body, encoding="utf-8")
    return pack_dir


def test_nepali_pack_loads_schema_2():
    pack = load_pack(NE)
    assert pack.schema == 2
    assert pack.script.strategy == "abugida"
    assert pack.script.harfbuzz_script == "Deva"
    assert "ksh" not in dict(pack.consonant_spellings)
    assert dict(pack.cluster_spellings)["ksh"] == "क्ष"


def test_duplicate_yaml_keys_are_rejected(tmp_path):
    pack_dir = _write_pack(
        tmp_path,
        """
schema: 2
id: xx
name: Duplicate
fonts:
  base: [fonts/noto/NotoSans-Regular.ttf]
script:
  strategy: alphabetic
  harfbuzz_script: Latn
  harfbuzz_language: en
letters:
  - { roman: [a], value: a }
dictionary:
  hello: one
  hello: two
""",
    )
    with pytest.raises(PackError, match="Duplicate YAML key"):
        load_pack(pack_dir)


def test_legacy_script_fields_are_rejected(tmp_path):
    pack_dir = _write_pack(
        tmp_path,
        """
schema: 2
id: xx
name: Legacy
hb_script: Deva
fonts:
  base: [fonts/noto/NotoSans-Regular.ttf]
script:
  strategy: alphabetic
  harfbuzz_script: Latn
  harfbuzz_language: en
letters:
  - { roman: [a], value: a }
""",
    )
    with pytest.raises(PackError, match="Legacy pack fields"):
        load_pack(pack_dir)


def test_alphabetic_strategy(tmp_path):
    pack_dir = _write_pack(
        tmp_path,
        """
schema: 2
id: ru
name: Example
fonts:
  base: [fonts/noto/NotoSans-Regular.ttf]
script:
  strategy: alphabetic
  harfbuzz_script: Cyrl
  harfbuzz_language: ru
letters:
  - { roman: [zh], value: ж }
  - { roman: [a], value: а }
  - { roman: [n], value: н }
dictionary:
  da: да
""",
    )
    engine = PhoneticEngine(load_pack(pack_dir))
    assert engine.transliterate_word("zhana") == "жана"
    assert engine.transliterate_word("da") == "да"
    assert [item.roman for item in engine.syllable_inventory()][:1] == ["zh"]


def test_syllabary_strategy(tmp_path):
    pack_dir = _write_pack(
        tmp_path,
        """
schema: 2
id: ja
name: Example
fonts:
  base: [fonts/noto/NotoSans-Regular.ttf]
script:
  strategy: syllabary
  harfbuzz_script: Hira
  harfbuzz_language: ja
syllables:
  - { roman: [ka], value: か }
  - { roman: [na], value: な }
  - { roman: [a], value: あ }
  - { roman: [n], value: ん }
""",
    )
    engine = PhoneticEngine(load_pack(pack_dir))
    assert engine.transliterate_word("kana") == "かな"
    assert engine.transliterate_text("ka n") == "か ん"


def test_yaml_12_keeps_no_as_a_spelling(tmp_path):
    pack_dir = _write_pack(
        tmp_path,
        """
schema: 2
id: ja
name: Example
fonts:
  base: [fonts/noto/NotoSans-Regular.ttf]
script:
  strategy: syllabary
  harfbuzz_script: Hira
  harfbuzz_language: ja
syllables:
  - { roman: [no], value: の }
  - { roman: [n], value: ん }
""",
    )
    engine = PhoneticEngine(load_pack(pack_dir))
    assert engine.transliterate_word("no") == "の"


def test_hangul_strategy_requires_tables(tmp_path):
    pack_dir = _write_pack(
        tmp_path,
        """
schema: 2
id: ko
name: Example
fonts:
  base: [fonts/noto/NotoSans-Regular.ttf]
script:
  strategy: hangul
  harfbuzz_script: Hang
  harfbuzz_language: ko
""",
    )
    with pytest.raises(PackError, match="initials and medials"):
        load_pack(pack_dir)
