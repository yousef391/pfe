"""
Step 2 Pipeline — Hybrid Entity Normalization & Ontology Linking.
Combines Rule Engine (abbreviations + exact match) with SapBERT (semantic match)
to normalize medical entities from Step 1 to HPO ontology codes.

Architecture (hybrid approach per State of the Art §2.6):
  1. Expand abbreviations (rule-based)
  2. Try exact match against HPO labels + synonyms (rule-based)
  3. If no exact match → use SapBERT semantic similarity (AI-based)
"""

import os
from step2.hpo_parser import get_hpo_terms
from step2.rule_engine import expand_abbreviations, ExactMatcher
from step2.normalizer import SapBERTLinker


class Step2Pipeline:
    """
    Hybrid Normalizer: Rules first, then SapBERT fallback.
    """

    def __init__(
        self,
        owl_path: str = None,
        similarity_threshold: float = 0.70,
    ):
        """
        Initialize Step 2 pipeline.

        Args:
            owl_path: path to hp.owl file
            similarity_threshold: minimum SapBERT score to accept a match
        """
        # Default path: hp.owl in project root
        if owl_path is None:
            project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            owl_path = os.path.join(project_root, "hp.owl")

        # 1. Parse / load HPO terms
        self.hpo_terms = get_hpo_terms(owl_path)

        # 2. Build exact matcher (rules)
        self.exact_matcher = ExactMatcher(self.hpo_terms)

        # 3. Build SapBERT linker (AI)
        self.sapbert = SapBERTLinker(
            self.hpo_terms,
            similarity_threshold=similarity_threshold,
        )

    def normalize_entity(self, entity_text: str) -> dict:
        """
        Normalize a single entity to an HPO concept.

        Args:
            entity_text: raw text from Step 1 (e.g. "loose joints", "htn")

        Returns:
            {
                "raw_text":        "loose joints",
                "expanded_text":   "loose joints",
                "hpo_id":          "HP:0001382",
                "hpo_name":        "Joint hypermobility",
                "match_type":      "sapbert_similarity",
                "confidence":      0.94,
                "matched":         True,
                "alternatives":    [...]
            }
        """
        raw = entity_text.strip()

        # Phase 1: Expand abbreviations
        expanded = expand_abbreviations(raw)

        result = {
            "raw_text": raw,
            "expanded_text": expanded,
            "hpo_id": None,
            "hpo_name": None,
            "match_type": "no_match",
            "confidence": 0.0,
            "matched": False,
            "alternatives": [],
        }

        # Phase 2: Try exact match (rules)
        exact = self.exact_matcher.match(expanded)
        if exact:
            result["hpo_id"] = exact["id"]
            result["hpo_name"] = exact["name"]
            result["match_type"] = exact["match_type"]
            result["confidence"] = exact["confidence"]
            result["matched"] = True
            return result

        # Phase 3: SapBERT semantic matching (AI fallback)
        sapbert_result = self.sapbert.link(expanded)
        if sapbert_result:
            result["hpo_id"] = sapbert_result["id"]
            result["hpo_name"] = sapbert_result["name"]
            result["match_type"] = sapbert_result["match_type"]
            result["confidence"] = sapbert_result["confidence"]
            result["matched"] = True
            result["alternatives"] = sapbert_result.get("alternatives", [])

        return result

    def normalize_step1_output(self, step1_entities: dict) -> dict:
        """
        Normalize all entities from Step 1 output.

        Args:
            step1_entities: dict from Step 1 like:
                {"problem": [{"text": "joint pain", "score": 0.99}, ...],
                 "treatment": [...],
                 "test": [...]}

        Returns:
            dict with same structure but each entity enriched with HPO info:
                {"problem": [
                    {"text": "joint pain", "ner_score": 0.99,
                     "hpo_id": "HP:...", "hpo_name": "...",
                     "match_type": "...", "confidence": 0.95,
                     "matched": True}, ...],
                 "treatment": [...],
                 "test": [...],
                 "stats": {"total": 15, "matched": 12, "unmatched": 3}}
        """
        normalized = {}
        total = 0
        matched = 0

        for category, entities in step1_entities.items():
            normalized[category] = []
            for ent in entities:
                text = ent["text"]
                total += 1

                norm = self.normalize_entity(text)

                normalized[category].append({
                    "text": text,
                    "ner_score": ent.get("score", 0),
                    "hpo_id": norm["hpo_id"],
                    "hpo_name": norm["hpo_name"],
                    "expanded_text": norm["expanded_text"],
                    "match_type": norm["match_type"],
                    "confidence": norm["confidence"],
                    "matched": norm["matched"],
                })

                if norm["matched"]:
                    matched += 1

        normalized["stats"] = {
            "total": total,
            "matched": matched,
            "unmatched": total - matched,
            "match_rate": round(matched / total * 100, 1) if total > 0 else 0,
        }

        return normalized
