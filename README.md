# Module de Pré-Analyse Clinique Hybride pour le Diagnostic des Maladies Rares

> Projet de Fin d'Études — ESI SBA 2025/2026  
> Ouddane Youcef Fahed & Ourred Islam Charaf Eddine  
> Encadré par : Dr. Mezrar Samiha & Dr. Keskes Nabil

## Architecture

Pipeline hybride neuro-symbolique en 4 modules :

```
Texte clinique brut
    │
    ▼
[Module 1] Désidentification (RoBERTa — obi/deid_roberta_i2b2)
    │
    ▼
[Module 2] Extraction NER (ClinicalBERT — samrawal/bert-base-uncased_clinical-ner)
    │
    ▼
[Module 3] Validation par Règles (NegEx + Détection d'incohérences)
    │
    ▼
[Module 4] Normalisation Ontologique Hybride (Exact Match + SapBERT)
    │
    ▼
Phenopacket JSON (ISO 4454:2022)
```

## Structure du Projet

```
code/
├── main_pipeline.py            # Pipeline unifié (Step1 → Step2 → Phenopacket)
├── run_all_notes.py            # Exécution sur les 10 notes + évaluation
├── mock_data.py                # 10 notes cliniques synthétiques de test
├── hp.owl                      # Ontologie HPO (73 MB)
├── hpo_terms.json              # Cache JSON parsé (4 MB)
├── sapbert_hpo_index.npz       # Index vectoriel SapBERT (30 MB)
│
├── step1/                      # Phase 1 : Prétraitement
│   ├── phi_remover.py          # Module 1 : Désidentification PHI
│   ├── clinical_ner.py         # Module 2 : Extraction NER
│   └── pipeline.py             # Orchestrateur Step 1
│
├── step2/                      # Phase 2 : Normalisation
│   ├── hpo_parser.py           # Parseur OWL itératif
│   ├── rule_engine.py          # Module 3 : NegEx + Règles
│   ├── normalizer.py           # Module 4 : SapBERT similarité cosinus
│   ├── phenopacket_builder.py  # Générateur Phenopackets ISO 4454
│   └── pipeline.py             # Orchestrateur Step 2
│
└── evaluation/                 # Évaluation quantitative
    ├── gold_standard.py        # Annotations de référence (ground truth)
    ├── metrics.py              # Précision, Rappel, F1-Score
    └── generate_results.py     # Génération de tableaux pour le mémoire
```

## Installation

```bash
pip install transformers torch pysbd numpy lxml
```

## Exécution

```bash
# Exécuter le pipeline sur les 10 notes cliniques
python run_all_notes.py

# Générer les tableaux de résultats pour le mémoire
python evaluation/generate_results.py
```

## Sortie

Le dossier `output/` contiendra :
- `NOTE_001_phenopacket.json` ... `NOTE_010_phenopacket.json` — Profils patients ISO 4454
- `NOTE_001_full_output.json` ... `NOTE_010_full_output.json` — Résultats complets
- `evaluation_report.json` — Métriques P, R, F1 (micro/macro)

## Technologies

| Composant | Modèle / Outil |
|-----------|---------------|
| Désidentification | `obi/deid_roberta_i2b2` (RoBERTa) |
| Extraction NER | `samrawal/bert-base-uncased_clinical-ner` (ClinicalBERT) |
| Normalisation sémantique | `cambridgeltl/SapBERT-from-PubMedBERT-fulltext` |
| Ontologies | HPO (Köhler, 2021), ORDO (Orphanet), UMLS (Bodenreider, 2004) |
| Format de sortie | Phenopackets ISO 4454:2022 (GA4GH) |
