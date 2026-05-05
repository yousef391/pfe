"""
Phenopacket Builder — Generates ISO 4454:2022 (GA4GH) compliant JSON.
Converts the pipeline output into the international standard format
for patient phenotypic data exchange.

Reference: https://phenopacket-schema.readthedocs.io/
"""

import json
import hashlib
from datetime import datetime


def build_phenopacket(
    note_id: str,
    step1_result: dict,
    step2_result: dict,
    patient_info: dict = None,
) -> dict:
    """
    Build a Phenopacket JSON from pipeline results.

    Args:
        note_id:       identifier for the clinical note (e.g. "NOTE_001")
        step1_result:  output from Step 1 pipeline
        step2_result:  output from Step 2 pipeline (normalized entities)
        patient_info:  optional dict with keys: sex, age, date_of_birth

    Returns:
        dict conforming to Phenopacket schema (ISO 4454:2022)
    """
    if patient_info is None:
        patient_info = {}

    # Generate a unique ID based on note content
    content_hash = hashlib.md5(
        step1_result.get("clean_text", note_id).encode()
    ).hexdigest()[:8]
    phenopacket_id = f"phenopacket-{note_id}-{content_hash}"

    # Build subject block
    subject = {
        "id": note_id,
    }
    if "sex" in patient_info:
        sex_map = {
            "male": "MALE", "m": "MALE",
            "female": "FEMALE", "f": "FEMALE",
        }
        subject["sex"] = sex_map.get(
            patient_info["sex"].lower(), "UNKNOWN_SEX"
        )
    if "age" in patient_info:
        subject["timeAtLastEncounter"] = {
            "age": {"iso8601duration": f"P{patient_info['age']}Y"}
        }
    if "date_of_birth" in patient_info:
        subject["dateOfBirth"] = patient_info["date_of_birth"]

    # Build phenotypicFeatures from normalized entities
    phenotypic_features = []
    seen_hpo = set()

    for category in ["problem", "treatment", "test"]:
        if category not in step2_result:
            continue
        for entity in step2_result[category]:
            if not entity.get("matched") or not entity.get("hpo_id"):
                continue
            hpo_id = entity["hpo_id"]
            # Avoid duplicates
            if hpo_id in seen_hpo:
                continue
            seen_hpo.add(hpo_id)

            feature = {
                "type": {
                    "id": hpo_id,
                    "label": entity.get("hpo_name", ""),
                },
                "excluded": entity.get("negated", False),
            }
            # Add evidence with NER score and match confidence
            feature["evidence"] = [{
                "evidenceCode": {
                    "id": "ECO:0000033",
                    "label": "author statement supported by traceable reference",
                },
                "reference": {
                    "id": note_id,
                    "description": (
                        f"NER: '{entity['text']}' (score={entity.get('ner_score', 0)}) "
                        f"| Match: {entity.get('match_type', 'unknown')} "
                        f"(conf={entity.get('confidence', 0)})"
                    ),
                },
            }]

            phenotypic_features.append(feature)

    # Build the complete Phenopacket
    phenopacket = {
        "id": phenopacket_id,
        "subject": subject,
        "phenotypicFeatures": phenotypic_features,
        "metaData": {
            "created": datetime.now().isoformat(),
            "createdBy": "clinical-preanalysis-pipeline-v1.0",
            "submittedBy": "ESI-SBA-PFE-2025",
            "resources": [
                {
                    "id": "hp",
                    "name": "Human Phenotype Ontology",
                    "url": "http://purl.obolibrary.org/obo/hp.owl",
                    "version": "2024-04-26",
                    "namespacePrefix": "HP",
                    "iriPrefix": "http://purl.obolibrary.org/obo/HP_",
                },
            ],
            "phenopacketSchemaVersion": "2.0",
        },
    }

    # Add stats from step2
    if "stats" in step2_result:
        phenopacket["_pipelineStats"] = step2_result["stats"]

    return phenopacket


def save_phenopacket(phenopacket: dict, output_path: str):
    """Save a Phenopacket to a JSON file."""
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(phenopacket, f, indent=2, ensure_ascii=False)
    print(f"  Phenopacket saved: {output_path}")


def save_all_phenopackets(phenopackets: list[dict], output_dir: str):
    """Save multiple Phenopackets to a directory."""
    import os
    os.makedirs(output_dir, exist_ok=True)
    for pp in phenopackets:
        note_id = pp["subject"]["id"]
        path = os.path.join(output_dir, f"{note_id}_phenopacket.json")
        save_phenopacket(pp, path)
