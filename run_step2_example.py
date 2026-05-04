"""
Run Step 1 → Step 2 end-to-end on a mock clinical note.
Demonstrates the full pipeline: PHI removal → NER → Normalization.
"""

import json
from step1.pipeline import run_step1
from step1.clinical_ner import ClinicalNER
from step2.pipeline import Step2Pipeline
from mock_data import raw_notes


def main():
    # ── Step 1: PHI Removal + NER ───────────────────────────────────
    print("=" * 60)
    print("STEP 1: Loading NER model...")
    print("=" * 60)
    ner = ClinicalNER()

    sample = raw_notes[0]  # Ehlers-Danlos note
    print(f"\nProcessing Note: {sample['id']}")

    step1_result = run_step1(raw_text=sample["text"], ner=ner)

    print(f"\nStep 1 extracted entities:")
    for cat, ents in step1_result["entities"].items():
        print(f"  {cat}: {[e['text'] for e in ents]}")

    # ── Step 2: Normalization ───────────────────────────────────────
    print("\n" + "=" * 60)
    print("STEP 2: Initializing Hybrid Normalizer...")
    print("=" * 60)
    normalizer = Step2Pipeline()

    print("\nNormalizing entities...")
    step2_result = normalizer.normalize_step1_output(step1_result["entities"])

    # ── Print results ───────────────────────────────────────────────
    print("\n" + "=" * 60)
    print("RESULTS: Normalized Entities")
    print("=" * 60)

    for category in ["problem", "treatment", "test"]:
        if category not in step2_result:
            continue
        entities = step2_result[category]
        print(f"\n-- {category.upper()} ({len(entities)} entities) --")

        for ent in entities:
            status = "[OK]" if ent["matched"] else "[X]"
            hpo = ent["hpo_id"] or "-"
            hpo_name = ent["hpo_name"] or "-"
            conf = f"{ent['confidence']:.2f}" if ent["confidence"] else "-"
            method = ent["match_type"]

            print(f"  {status} \"{ent['text']}\"")
            if ent["expanded_text"] != ent["text"]:
                print(f"      expanded: \"{ent['expanded_text']}\"")
            print(f"      -> {hpo} | {hpo_name} | {method} | conf={conf}")

    # ── Stats ───────────────────────────────────────────────────────
    stats = step2_result["stats"]
    print(f"\n-- STATS --")
    print(f"  Total entities:  {stats['total']}")
    print(f"  Matched (HPO):   {stats['matched']}")
    print(f"  Unmatched:       {stats['unmatched']}")
    print(f"  Match rate:      {stats['match_rate']}%")

    # Save full output to JSON
    output_file = "step2_output.json"
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(step2_result, f, indent=2, ensure_ascii=False)
    print(f"\nFull output saved to {output_file}")


if __name__ == "__main__":
    main()
