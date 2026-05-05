"""
Main Pipeline — Unified end-to-end execution.
Connects Step 1 (PHI removal + NER) -> Step 2 (Normalization) -> Phenopacket output.

Usage:
    from main_pipeline import FullPipeline
    pipeline = FullPipeline()
    result = pipeline.process("Patient presents with joint pain...")
"""

import os
import sys
import json

# Add project root to path
PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from step1.pipeline import run_step1
from step1.clinical_ner import ClinicalNER
from step2.pipeline import Step2Pipeline
from step2.phenopacket_builder import build_phenopacket, save_phenopacket


class FullPipeline:
    """
    Complete clinical pre-analysis pipeline.
    Step 1: De-identification + NER extraction
    Step 2: Hybrid normalization (Rules + SapBERT)
    Output: Phenopacket JSON (ISO 4454:2022)
    """

    def __init__(self, owl_path: str = None, similarity_threshold: float = 0.70):
        """
        Initialize all pipeline components.
        This loads all models (may take 30-60 seconds on first run).
        """
        print("=" * 60)
        print("Initializing Full Clinical Pre-Analysis Pipeline")
        print("=" * 60)

        # Step 1 components
        print("\n[Step 1] Loading NER model...")
        self.ner = ClinicalNER()

        # Step 2 components
        print("\n[Step 2] Loading normalization engine...")
        self.step2 = Step2Pipeline(
            owl_path=owl_path,
            similarity_threshold=similarity_threshold,
        )

        print("\n Pipeline ready.\n")

    def process(
        self,
        clinical_text: str,
        note_id: str = "UNKNOWN",
        patient_info: dict = None,
    ) -> dict:
        """
        Process a clinical note end-to-end.

        Args:
            clinical_text: raw clinical note text
            note_id:       identifier for the note
            patient_info:  optional dict with sex, age, date_of_birth

        Returns:
            {
                "note_id": "NOTE_001",
                "step1": { step 1 output },
                "step2": { step 2 output },
                "phenopacket": { ISO 4454 JSON },
            }
        """
        print(f"Processing {note_id}...")

        # Step 1: De-identify + Extract entities
        step1_result = run_step1(clinical_text, ner=self.ner)
        n_entities = sum(
            len(v) for k, v in step1_result["entities"].items()
        )
        print(f"  Step 1: {n_entities} entities extracted")

        # Step 2: Normalize entities to HPO
        step2_result = self.step2.normalize_step1_output(
            step1_result["entities"]
        )
        stats = step2_result.get("stats", {})
        print(f"  Step 2: {stats.get('matched', 0)}/{stats.get('total', 0)} "
              f"normalized ({stats.get('match_rate', 0)}%)")

        # Build Phenopacket
        phenopacket = build_phenopacket(
            note_id=note_id,
            step1_result=step1_result,
            step2_result=step2_result,
            patient_info=patient_info,
        )
        n_features = len(phenopacket.get("phenotypicFeatures", []))
        print(f"  Phenopacket: {n_features} phenotypic features")

        return {
            "note_id": note_id,
            "step1": step1_result,
            "step2": step2_result,
            "phenopacket": phenopacket,
        }

    def process_and_save(
        self,
        clinical_text: str,
        note_id: str,
        output_dir: str = "output",
        patient_info: dict = None,
    ) -> dict:
        """Process a note and save all outputs to disk."""
        os.makedirs(output_dir, exist_ok=True)

        result = self.process(clinical_text, note_id, patient_info)

        # Save Phenopacket
        pp_path = os.path.join(output_dir, f"{note_id}_phenopacket.json")
        save_phenopacket(result["phenopacket"], pp_path)

        # Save full pipeline output
        full_path = os.path.join(output_dir, f"{note_id}_full_output.json")
        # Remove non-serializable parts
        saveable = {
            "note_id": note_id,
            "step1": {
                "clean_text": result["step1"]["clean_text"],
                "phi_map": result["step1"]["phi_map"],
                "entities": result["step1"]["entities"],
            },
            "step2": result["step2"],
        }
        with open(full_path, "w", encoding="utf-8") as f:
            json.dump(saveable, f, indent=2, ensure_ascii=False)

        return result
