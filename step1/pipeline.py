"""
Step 1 Pipeline — Combines PHI removal + Clinical NER.
Two stages: de-identify text first, then extract medical entities.
"""

from step1.phi_remover import process_phi
from step1.clinical_ner import ClinicalNER


def run_step1(raw_text: str, ner: ClinicalNER = None) -> dict:
    """
    Full Step 1: PHI removal -> NER extraction.

    Args:
        raw_text: raw clinical note
        ner: pre-loaded ClinicalNER instance (pass it to avoid reloading)

    Returns:
        {
            "clean_text": "de-identified text",
            "phi_map": {"PATIENT": "John D.", ...},
            "entities": {"problem": [...], "treatment": [...], "test": [...]}
        }
    """
    if ner is None:
        ner = ClinicalNER()

    # Stage 1: Remove PHI
    phi = process_phi(raw_text)

    # Stage 2: Extract entities from clean text
    entities = ner(phi["clean_text"])

    return {
        "clean_text": phi["clean_text"],
        "phi_map": phi["phi_map"],
        "entities": entities,
    }
