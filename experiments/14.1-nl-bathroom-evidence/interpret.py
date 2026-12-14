"""Interpret a bounded Dutch bathroom requirement without reading inventory."""

from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import re


STUDY_14 = Path(__file__).resolve().parent.parent / "14-nl-amenity-search"
BASELINE_GRAMMAR = STUDY_14 / "grammar.json"

ROOM = r"(?:een )?(?:hotel)?kamer"
PRIVATE = r"(?:eigen badkamer|priv[eé][ -]?badkamer|eigen sanitair)"
SHARED = r"(?:gedeelde|gemeenschappelijke) badkamer"
FIXTURES = r"(?:(?:het )?toilet en (?:de )?douche|(?:de )?douche en (?:het )?toilet)"
REQUEST = r"(?:(?:ik zoek|ik wil(?: graag)?|mag ik|graag) )?"
POLITENESS = r"(?: graag| alsjeblieft| alstublieft)?"

# Match complete utterances. Extra requirements and soft preferences fall through.
RULES = {
    "require": (
        rf"{REQUEST}{ROOM}(?: krijgen| boeken)? met (?:een )?{PRIVATE}",
        rf"(?:een )?{PRIVATE} (?:is (?:voor mij )?(?:verplicht|vereist|een must|nodig)|is noodzakelijk)",
        rf"ik (?:wil (?:een )?{PRIVATE}|heb (?:een )?{PRIVATE} nodig)",
        rf"ik wil {FIXTURES} niet delen",
        rf"ik wil {FIXTURES} voor mezelf",
    ),
    "exclude": (
        rf"{REQUEST}{ROOM}(?: krijgen| boeken)? zonder (?:een )?{PRIVATE}",
        rf"(?:ik wil|graag) geen {PRIVATE}",
        rf"(?:een )?{PRIVATE} wil ik niet",
        rf"{REQUEST}(?:alleen|uitsluitend) {ROOM} met (?:een )?{SHARED}",
    ),
    "waive": (
        rf"(?:een )?{PRIVATE} (?:is (?:voor mij )?niet (?:nodig|vereist)|hoeft (?:voor mij )?niet(?: per se)?)",
        rf"(?:een )?{SHARED} (?:is (?:ook )?(?:goed|prima)|mag(?: ook)?)",
        rf"het maakt (?:me|mij) niet uit of er (?:een )?{PRIVATE} is",
        r"het maakt (?:me|mij) niet uit of de badkamer (?:privé of gedeeld|gedeeld of privé) is",
    ),
}


def policies():
    spec = spec_from_file_location("study_14_amenities", STUDY_14 / "run.py")
    baseline = module_from_spec(spec)
    spec.loader.exec_module(baseline)
    grammar = json.loads(BASELINE_GRAMMAR.read_text(encoding="utf-8"))
    parser = baseline.build_parser(grammar)
    patterns = {
        intent: re.compile(r"(?:" + "|".join(forms) + ")" + POLITENESS)
        for intent, forms in RULES.items()
    }
    exact_intents = {
        ("private_bathroom", "yes"): "require",
        ("private_bathroom", "no"): "exclude",
    }

    def exact(query):
        return exact_intents.get(baseline.parse_query(query, parser), "hold")

    def expanded(query):
        normalized = baseline.normalize(query)
        matches = [intent for intent, pattern in patterns.items() if pattern.fullmatch(normalized)]
        if len(matches) == 1:
            return matches[0]
        if matches:
            return "hold"
        return exact(query)

    return {"exact": exact, "expanded": expanded}
