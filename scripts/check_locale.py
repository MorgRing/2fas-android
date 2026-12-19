#!/usr/bin/env python3
"""Validate the Czech Android resource file against the English source."""
from collections import Counter
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
EN = ROOT / "core/locale/src/main/res/values/strings.xml"
CS = ROOT / "core/locale/src/main/res/values-cs-rCZ/strings.xml"
PLACEHOLDER = re.compile(r"%(?:\d+\$)?[sd]")

def load(path):
    try:
        tree = ET.parse(path)
    except ET.ParseError as exc:
        raise SystemExit(f"XML chyba v {path}: {exc}")
    root = tree.getroot()
    if root.tag != "resources":
        raise SystemExit(f"{path}: kořenový element není <resources>")
    resources = {}
    duplicates = []
    for item in root:
        if item.tag not in ("string", "plurals"):
            continue
        name = item.attrib.get("name")
        if not name:
            raise SystemExit(f"{path}: {item.tag} bez atributu name")
        if name in resources:
            duplicates.append(name)
        resources[name] = item
    return resources, duplicates

def placeholders(element):
    text = "".join(element.itertext())
    return Counter(PLACEHOLDER.findall(text))

def main():
    en, en_dupes = load(EN)
    cs, cs_dupes = load(CS)
    errors = []
    missing = sorted(set(en) - set(cs))
    extra = sorted(set(cs) - set(en))
    if en_dupes:
        errors.append("Duplicitní klíče v anglickém originálu: " + ", ".join(en_dupes))
    if cs_dupes:
        errors.append("Duplicitní klíče v češtině: " + ", ".join(cs_dupes))
    if missing:
        errors.append("Chybějící české klíče: " + ", ".join(missing))
    if extra:
        errors.append("Přebytečné české klíče: " + ", ".join(extra))

    for name in sorted(set(en) & set(cs)):
        source, target = en[name], cs[name]
        if source.tag != target.tag:
            errors.append(f"{name}: typ zdroje {source.tag} neodpovídá {target.tag}")
            continue
        if source.tag == "string":
            if placeholders(source) != placeholders(target):
                errors.append(
                    f"{name}: placeholdery nesouhlasí "
                    f"(EN {dict(placeholders(source))}, CS {dict(placeholders(target))})"
                )
        if source.tag == "plurals":
            en_items = {x.attrib.get("quantity"): x for x in source.findall("item")}
            cs_items = {x.attrib.get("quantity"): x for x in target.findall("item")}
            # Android plural categories are locale-specific. Czech legitimately
            # uses one/few/other while English commonly uses one/other.
            if not {"one", "other"}.issubset(cs_items):
                errors.append(f"{name}: český plurál musí obsahovat kategorie one a other")
            for quantity, target_item in cs_items.items():
                reference_item = en_items.get(quantity)
                if reference_item is None:
                    reference_item = en_items.get("other")
                if reference_item is None:
                    errors.append(f"{name}: nelze ověřit kategorii plurálu {quantity}")
                    continue
                if placeholders(reference_item) != placeholders(target_item):
                    errors.append(
                        f"{name}[{quantity}]: placeholdery nesouhlasí "
                        f"(EN {dict(placeholders(reference_item))}, CS {dict(placeholders(target_item))})"
                    )

    print(f"Anglický originál: {len(en)} položek")
    print(f"Český překlad:     {len(cs)} položek")
    print(f"Chybějící klíče:   {len(missing)}")
    print(f"Přebytečné klíče:  {len(extra)}")
    print(f"Duplicitní klíče:  {len(cs_dupes)}")
    print(f"Chyby:             {len(errors)}")
    if errors:
        for error in errors:
            print("CHYBA:", error)
        return 1
    print("OK: XML, klíče, placeholdery a plurály jsou v pořádku.")
    return 0

if __name__ == "__main__":
    sys.exit(main())
