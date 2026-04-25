"""
Step 1 Test — PHI Removal + Clinical NER on raw clinical notes
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from step1.phi_remover import process_phi
from step1.clinical_ner import ClinicalNER
from step1.pipeline import run_step1
from mock_data import raw_notes

# Load NER model once
ner = ClinicalNER()

print("=" * 60)
print("  STEP 1: PHI Removal + NER on Raw Clinical Notes")
print("=" * 60)

for note in raw_notes:
    out = run_step1(note["text"], ner=ner)

    # Count entities per label
    ent_summary = {label: len(ents) for label, ents in out["entities"].items()}
    total_ents = sum(ent_summary.values())

    print(f"\n{'='*60}")
    print(f"  [{note['id']}]")
    print(f"{'='*60}")

    # PHI found
    if out["phi_map"]:
        print(f"  PHI removed:")
        for k, v in out["phi_map"].items():
            val = str(v)[:40]
            print(f"    {k:12s}: {val}")
    else:
        print(f"  PHI removed: none")

    # Entities
    print(f"\n  Entities ({total_ents} total):")
    for label, ents in out["entities"].items():
        texts = [e["text"] for e in ents]
        print(f"    [{label}] ({len(ents)})")
        for t in texts:
            print(f"      - {t}")

# ── Summary ──────────────────────────────────────────────────
print("\n" + "=" * 60)
print("  SUMMARY")
print("=" * 60)

all_totals = {}
for note in raw_notes:
    out = run_step1(note["text"], ner=ner)
    phi_count = len(out["phi_map"])
    for label, ents in out["entities"].items():
        all_totals[label] = all_totals.get(label, 0) + len(ents)
    ent_count = sum(len(v) for v in out["entities"].values())
    print(f"  [{note['id']}] PHI: {phi_count:2d} | Entities: {ent_count:2d}")

print(f"\n  Entity totals across {len(raw_notes)} notes:")
for label, count in sorted(all_totals.items()):
    print(f"    {label}: {count}")
print(f"    TOTAL: {sum(all_totals.values())}")
