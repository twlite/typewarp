"""Merge compiler-generated GSUB lookups into an existing font.

feaLib replaces a font's GSUB table. Transliteration lookups have to be appended
so native script shaping in the base font keeps working.
"""

from __future__ import annotations

from fontTools.ttLib import TTFont
from fontTools.ttLib.tables.otTables import Lookup


def merge_gsub(base: TTFont, extra: TTFont, scripts: tuple[str, ...] = ("DFLT", "latn")) -> None:
    if "GSUB" not in extra:
        raise ValueError("Compiled feature font has no GSUB table")
    if "GSUB" not in base:
        base["GSUB"] = extra["GSUB"]
        return

    base_table = base["GSUB"].table
    extra_table = extra["GSUB"].table
    lookup_offset = base_table.LookupList.LookupCount

    for lookup in extra_table.LookupList.Lookup:
        _remap_lookup(lookup, lookup_offset)

    base_table.LookupList.Lookup.extend(extra_table.LookupList.Lookup)
    base_table.LookupList.LookupCount = len(base_table.LookupList.Lookup)

    feature_offset = base_table.FeatureList.FeatureCount
    remapped_features: dict[str, list[int]] = {}
    for index, record in enumerate(extra_table.FeatureList.FeatureRecord):
        record.Feature.LookupListIndex = [item + lookup_offset for item in record.Feature.LookupListIndex]
        record.Feature.LookupCount = len(record.Feature.LookupListIndex)
        remapped_features.setdefault(record.FeatureTag, []).append(feature_offset + index)
    base_table.FeatureList.FeatureRecord.extend(extra_table.FeatureList.FeatureRecord)
    base_table.FeatureList.FeatureCount = len(base_table.FeatureList.FeatureRecord)

    existing_scripts = {record.ScriptTag: record.Script for record in base_table.ScriptList.ScriptRecord}
    for script_tag in scripts:
        script = existing_scripts.get(script_tag)
        if script is None:
            script = _copy_script(extra_table, script_tag, feature_offset)
            if script is None:
                continue
            record = extra_table.ScriptList.ScriptRecord[0].__class__()
            record.ScriptTag = script_tag
            record.Script = script
            base_table.ScriptList.ScriptRecord.append(record)
            continue
        _detach_latin_ligatures(base_table, script)
        _attach_features(base_table, script, remapped_features)

    base_table.ScriptList.ScriptRecord.sort(key=lambda record: record.ScriptTag)
    base_table.ScriptList.ScriptCount = len(base_table.ScriptList.ScriptRecord)


def _detach_latin_ligatures(table, script) -> None:
    # Latin presentation ligatures (fi, ffi, etc.) consume the input before
    # the transliteration dictionary can match it. Keep native-script
    # features intact by detaching only the Latin/default language references.
    langsys_list = [script.DefaultLangSys] if script.DefaultLangSys else []
    langsys_list.extend(record.LangSys for record in script.LangSysRecord or [])
    for langsys in langsys_list:
        langsys.FeatureIndex = [
            index for index in langsys.FeatureIndex
            if table.FeatureList.FeatureRecord[index].FeatureTag not in {"liga", "clig", "dlig", "hlig"}
        ]
        langsys.FeatureCount = len(langsys.FeatureIndex)


def _attach_features(table, script, remapped_features: dict[str, list[int]]) -> None:
    langsys_list = []
    if script.DefaultLangSys:
        langsys_list.append(script.DefaultLangSys)
    for record in script.LangSysRecord or []:
        langsys_list.append(record.LangSys)
    for langsys in langsys_list:
        for tag, indices in remapped_features.items():
            existing = next(
                (
                    feature_index
                    for feature_index in langsys.FeatureIndex
                    if table.FeatureList.FeatureRecord[feature_index].FeatureTag == tag
                ),
                None,
            )
            if existing is None:
                langsys.FeatureIndex.extend(indices)
            else:
                dest = table.FeatureList.FeatureRecord[existing].Feature
                for extra_index in indices:
                    src = table.FeatureList.FeatureRecord[extra_index].Feature
                    dest.LookupListIndex.extend(src.LookupListIndex)
                dest.LookupCount = len(dest.LookupListIndex)
        langsys.FeatureIndex = sorted(set(langsys.FeatureIndex))
        langsys.FeatureCount = len(langsys.FeatureIndex)


def _copy_script(extra_table, script_tag: str, feature_offset: int):
    for record in extra_table.ScriptList.ScriptRecord:
        if record.ScriptTag == script_tag:
            script = record.Script
            if script.DefaultLangSys:
                script.DefaultLangSys.FeatureIndex = [
                    index + feature_offset for index in script.DefaultLangSys.FeatureIndex
                ]
                script.DefaultLangSys.FeatureCount = len(script.DefaultLangSys.FeatureIndex)
            return script
    return None


def _remap_lookup(lookup: Lookup, offset: int) -> None:
    for subtable in lookup.SubTable:
        lookup_type = lookup.LookupType
        table = subtable
        if lookup_type == 7:
            lookup_type = subtable.ExtensionLookupType
            table = subtable.ExtSubTable
        _remap_subtable(lookup_type, table, offset)


def _remap_subtable(lookup_type: int, table, offset: int) -> None:
    if lookup_type not in {5, 6}:
        return
    records = getattr(table, "SubstLookupRecord", None)
    if records:
        for record in records:
            record.LookupListIndex += offset
    for set_name, rule_name in (
        ("SubRuleSet", "SubRule"),
        ("SubClassSet", "SubClassRule"),
        ("ChainSubRuleSet", "ChainSubRule"),
        ("ChainSubClassSet", "ChainSubClassRule"),
    ):
        rule_sets = getattr(table, set_name, None)
        if not rule_sets:
            continue
        for rule_set in rule_sets:
            if not rule_set:
                continue
            for rule in getattr(rule_set, rule_name):
                for record in rule.SubstLookupRecord:
                    record.LookupListIndex += offset
