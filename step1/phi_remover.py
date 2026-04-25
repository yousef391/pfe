"""
PHI Remover — De-identifies clinical text using obi/deid_roberta_i2b2.
Detects patient names, dates, IDs, etc. and replaces them with [CATEGORY] tags.
Returns clean text + a map of what was removed.
"""

import re
from transformers import pipeline


# Load de-identification model
deid = pipeline(
    "ner",
    model="obi/deid_roberta_i2b2",
    aggregation_strategy="first"
)

PHI_CATEGORIES = {
    "NAME", "PATIENT", "DOCTOR", "DATE", "AGE",
    "LOCATION", "PHONE", "ID", "HOSPITAL", "EMAIL", "USERNAME"
}


def process_phi(text: str) -> dict:
    """
    Remove Protected Health Information from clinical text.

    Args:
        text: raw clinical note

    Returns:
        {"clean_text": "...", "phi_map": {"PATIENT": "John D.", "DATE": "03/15/1968", ...}}
    """
    entities = deid(text)

    # Merge fragmented PHI values (e.g. "John" + "D." -> "John D.")
    phi_raw = {}
    for ent in entities:
        cat = ent["entity_group"].upper()
        score = round(float(ent["score"]), 3)
        if cat not in PHI_CATEGORIES:
            continue
        value = ent["word"].strip()
        if cat not in phi_raw:
            phi_raw[cat] = {"value": value, "score": score, "end": ent["end"]}
        else:
            prev = phi_raw[cat]
            # Adjacent fragments -> merge
            if ent["start"] - prev["end"] <= 2:
                prev["value"] += value
                prev["end"] = ent["end"]
            else:
                # Not adjacent -> treat as separate value
                if not isinstance(prev["value"], list):
                    prev["value"] = [prev["value"]]
                prev["value"].append(value)

    phi_map = {k: v["value"] for k, v in phi_raw.items()}

    # Replace PHI in text with [CATEGORY] tags
    for ent in sorted(entities, key=lambda x: x["start"], reverse=True):
        cat = ent["entity_group"].upper()
        if cat in PHI_CATEGORIES:
            text = text[:ent["start"]] + f"[{cat}]" + text[ent["end"]:]

    # Collapse repeated adjacent tags: [PATIENT][PATIENT] -> [PATIENT]
    for cat in PHI_CATEGORIES:
        text = re.sub(rf'(\[{cat}\]\s*)+', f'[{cat}] ', text)

    return {"clean_text": text.strip(), "phi_map": phi_map}
