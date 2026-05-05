"""
Run All Notes — Execute the full pipeline on all 10 test clinical notes
and evaluate results against gold standard.

Usage:
    python run_all_notes.py
"""

import os
import sys
import json
import time

PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from mock_data import raw_notes
from main_pipeline import FullPipeline
from evaluation.gold_standard import GOLD_STANDARD, get_all_note_ids
from evaluation.metrics import evaluate_note, compute_aggregate_metrics

# Convert raw_notes list to dict keyed by note ID
CLINICAL_NOTES = {note["id"]: note for note in raw_notes}


def main():
    output_dir = os.path.join(PROJECT_ROOT, "output")
    os.makedirs(output_dir, exist_ok=True)

    print("=" * 60)
    print(" CLINICAL PRE-ANALYSIS PIPELINE — FULL EVALUATION")
    print("=" * 60)

    # Initialize pipeline (loads all models)
    start_init = time.time()
    pipeline = FullPipeline()
    init_time = round(time.time() - start_init, 1)
    print(f"\nInitialization time: {init_time}s\n")

    # Process all notes
    all_results = {}
    all_metrics = []

    note_ids = get_all_note_ids()

    for note_id in note_ids:
        print(f"\n{'='*40}")
        print(f" {note_id}")
        print(f"{'='*40}")

        # Get clinical text
        note_data = CLINICAL_NOTES.get(note_id, {})
        clinical_text = note_data.get("text", "")
        patient_info = note_data.get("patient_info", {})

        if not clinical_text:
            print(f"  WARNING: No text found for {note_id}, skipping.")
            continue

        # Run pipeline
        start = time.time()
        result = pipeline.process_and_save(
            clinical_text=clinical_text,
            note_id=note_id,
            output_dir=output_dir,
            patient_info=patient_info,
        )
        elapsed = round(time.time() - start, 2)
        print(f"  Processing time: {elapsed}s")

        # Evaluate against gold standard
        gold = GOLD_STANDARD.get(note_id, {})
        if gold:
            metrics = evaluate_note(result["step2"], gold)
            metrics["note_id"] = note_id
            metrics["pathology"] = gold.get("pathology", "Unknown")
            metrics["processing_time"] = elapsed
            all_metrics.append(metrics)

            print(f"  Evaluation: P={metrics['precision']:.3f} "
                  f"R={metrics['recall']:.3f} F1={metrics['f1']:.3f}")
            if metrics["missed"]:
                print(f"  Missed HPO: {metrics['missed']}")

        all_results[note_id] = {
            "step2": result["step2"],
            "phenopacket_features": len(
                result["phenopacket"].get("phenotypicFeatures", [])
            ),
        }

    # Compute aggregate metrics
    print(f"\n{'='*60}")
    print(" AGGREGATE RESULTS")
    print(f"{'='*60}")

    if all_metrics:
        agg = compute_aggregate_metrics(all_metrics)

        print(f"\n  Notes processed:    {len(all_metrics)}")
        print(f"  Total TP:           {agg['total_tp']}")
        print(f"  Total FP:           {agg['total_fp']}")
        print(f"  Total FN:           {agg['total_fn']}")
        print(f"\n  Micro Precision:    {agg['micro_precision']:.4f}")
        print(f"  Micro Recall:       {agg['micro_recall']:.4f}")
        print(f"  Micro F1:           {agg['micro_f1']:.4f}")
        print(f"\n  Macro Precision:    {agg['macro_precision']:.4f}")
        print(f"  Macro Recall:       {agg['macro_recall']:.4f}")
        print(f"  Macro F1:           {agg['macro_f1']:.4f}")

        # Save evaluation report
        report = {
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
            "init_time_seconds": init_time,
            "per_note_metrics": all_metrics,
            "aggregate": agg,
        }
        report_path = os.path.join(output_dir, "evaluation_report.json")
        with open(report_path, "w", encoding="utf-8") as f:
            json.dump(report, f, indent=2, ensure_ascii=False)
        print(f"\n  Report saved: {report_path}")

    print(f"\n  All outputs saved to: {output_dir}/")
    print(f"  Phenopackets: {len(all_results)} files")
    print("\n Done!\n")


if __name__ == "__main__":
    main()
