import json
from step1.pipeline import run_step1
from step1.clinical_ner import ClinicalNER
from mock_data import raw_notes

def main():
    print("Loading models... (this might take a few seconds on the first run)")
    # We initialize the NER model once here so we can reuse it
    ner_model = ClinicalNER()
    
    # Take the first clinical note from our mock data
    sample_note = raw_notes[0]
    print(f"\nProcessing Note ID: {sample_note['id']}")
    
    # Run Step 1
    results = run_step1(raw_text=sample_note['text'], ner=ner_model)
    
    # Print the results nicely
    print("\n" + "="*50)
    print("CLEAN TEXT (PHI Removed):")
    print("="*50)
    print(results['clean_text'])
    
    print("\n" + "="*50)
    print("EXTRACTED PHI MAP:")
    print("="*50)
    print(json.dumps(results['phi_map'], indent=2))
    
    print("\n" + "="*50)
    print("EXTRACTED MEDICAL ENTITIES:")
    print("="*50)
    print(json.dumps(results['entities'], indent=2))

if __name__ == "__main__":
    main()
