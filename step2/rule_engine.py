"""
Rule Engine — Deterministic pre-processing and exact matching.
Two responsibilities:
  1. Expand clinical abbreviations (hx → history, HTN → hypertension, etc.)
  2. Exact-match entities against the HPO synonym lookup table.
This is the "rules" half of the hybrid approach (State of the Art §2.6).
"""


# ── Clinical abbreviation dictionary ────────────────────────────────────────
# Common abbreviations found in clinical notes.
# Sources: medical transcription guides, i2b2 corpus patterns.
ABBREVIATIONS = {
    # General
    "hx":      "history",
    "dx":      "diagnosis",
    "tx":      "treatment",
    "rx":      "prescription",
    "sx":      "symptoms",
    "pt":      "patient",
    "pts":     "patients",
    "yo":      "year old",
    "y/o":     "year old",
    "f/u":     "follow up",
    "c/w":     "consistent with",
    "s/p":     "status post",
    "w/":      "with",
    "w/o":     "without",
    "b/l":     "bilateral",
    "bilat":   "bilateral",
    "r/o":     "rule out",
    "prn":     "as needed",
    "bid":     "twice daily",
    "tid":     "three times daily",
    "qd":      "once daily",
    "qhs":     "at bedtime",
    "po":      "by mouth",
    "iv":      "intravenous",
    "im":      "intramuscular",

    # Cardiovascular
    "htn":     "hypertension",
    "afib":    "atrial fibrillation",
    "mi":      "myocardial infarction",
    "chf":     "congestive heart failure",
    "cad":     "coronary artery disease",
    "dvt":     "deep vein thrombosis",
    "pe":      "pulmonary embolism",
    "bp":      "blood pressure",
    "hr":      "heart rate",
    "rrr":     "regular rate and rhythm",
    "nsr":     "normal sinus rhythm",

    # Respiratory
    "sob":     "shortness of breath",
    "copd":    "chronic obstructive pulmonary disease",
    "uri":     "upper respiratory infection",
    "cta":     "clear to auscultation",

    # Gastrointestinal
    "gerd":    "gastroesophageal reflux disease",
    "gi":      "gastrointestinal",
    "n/v":     "nausea and vomiting",
    "abd":     "abdominal",

    # Neurological
    "cva":     "cerebrovascular accident",
    "tia":     "transient ischemic attack",
    "loc":     "loss of consciousness",
    "ms":      "mental status",
    "cn":      "cranial nerves",

    # Musculoskeletal
    "rom":     "range of motion",
    "ue":      "upper extremity",
    "le":      "lower extremity",
    "ot":      "occupational therapy",
    "pt":      "physical therapy",

    # Laboratory
    "cbc":     "complete blood count",
    "cmp":     "comprehensive metabolic panel",
    "bun":     "blood urea nitrogen",
    "cr":      "creatinine",
    "hgb":     "hemoglobin",
    "hct":     "hematocrit",
    "plt":     "platelets",
    "wbc":     "white blood cell count",
    "ldh":     "lactate dehydrogenase",
    "ast":     "aspartate aminotransferase",
    "alt":     "alanine aminotransferase",
    "inr":     "international normalized ratio",
    "pft":     "pulmonary function test",
    "fev1":    "forced expiratory volume in 1 second",
    "fvc":     "forced vital capacity",

    # Allergy / Immune
    "nkda":    "no known drug allergies",

    # Genetics
    "hbs":     "hemoglobin S",
    "hbss":    "sickle cell disease homozygous",

    # Other
    "dm":      "diabetes mellitus",
    "dm2":     "diabetes mellitus type 2",
    "ckd":     "chronic kidney disease",
    "esrd":    "end stage renal disease",
    "bmi":     "body mass index",
    "pmh":     "past medical history",
    "fhx":     "family history",
    "ros":     "review of systems",
    "a/p":     "assessment and plan",
    "cc":      "chief complaint",
    "hpi":     "history of present illness",
    "ra":      "room air",
    "spo2":    "oxygen saturation",
    "nsvd":    "normal spontaneous vaginal delivery",
}


def expand_abbreviations(text: str) -> str:
    """
    Expand known clinical abbreviations in the input text.
    Preserves original text if no abbreviation is found.

    Args:
        text: entity text from Step 1 (e.g. "htn", "nkda")

    Returns:
        Expanded text (e.g. "hypertension", "no known drug allergies")
    """
    lower = text.strip().lower()

    # Direct full-match first (most common case for NER entities)
    if lower in ABBREVIATIONS:
        return ABBREVIATIONS[lower]

    return text


class ExactMatcher:
    """
    Builds an exact-match lookup table from HPO terms + their synonyms.
    Provides O(1) lookup for any known phrase.
    """

    def __init__(self, hpo_terms: list[dict]):
        """
        Args:
            hpo_terms: list of HPO term dicts from hpo_parser
        """
        # Map: lowercase phrase → {"id": "HP:...", "name": "...", "match_type": "..."}
        self.lookup = {}
        self._build_lookup(hpo_terms)

    def _build_lookup(self, terms: list[dict]):
        """Build the lowercase lookup table from HPO terms."""
        for term in terms:
            hpo_id = term["id"]
            name = term["name"]

            # Add the official label
            self.lookup[name.lower()] = {
                "id": hpo_id,
                "name": name,
                "match_type": "exact_label",
            }

            # Add all exact synonyms
            for syn in term.get("exact_synonyms", []):
                key = syn.lower()
                if key not in self.lookup:
                    self.lookup[key] = {
                        "id": hpo_id,
                        "name": name,
                        "match_type": "exact_synonym",
                    }

            # Add all related synonyms (lower priority)
            for syn in term.get("related_synonyms", []):
                key = syn.lower()
                if key not in self.lookup:
                    self.lookup[key] = {
                        "id": hpo_id,
                        "name": name,
                        "match_type": "related_synonym",
                    }

        print(f"ExactMatcher built with {len(self.lookup)} entries")

    def match(self, text: str) -> dict | None:
        """
        Try to find an exact match for the given text.

        Args:
            text: entity text (already abbreviation-expanded)

        Returns:
            Match dict or None if no match found
            {"id": "HP:0001382", "name": "Joint hypermobility",
             "match_type": "exact_synonym", "confidence": 1.0}
        """
        key = text.strip().lower()
        result = self.lookup.get(key)
        if result:
            return {
                "id": result["id"],
                "name": result["name"],
                "match_type": result["match_type"],
                "confidence": 1.0,
            }
        return None
