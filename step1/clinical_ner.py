"""
Clinical NER — Extracts medical entities using ClinicalBERT.
Model: samrawal/bert-base-uncased_clinical-ner (trained on i2b2)
Labels: problem (symptoms/diagnoses), treatment, test
Handles long texts via sentence chunking.
"""

import re
import pysbd
from transformers import AutoTokenizer, AutoModelForTokenClassification, pipeline


class ClinicalNER:
    def __init__(self, model_name: str = "samrawal/bert-base-uncased_clinical-ner"):
        self.tokenizer = AutoTokenizer.from_pretrained(model_name)
        self.model = AutoModelForTokenClassification.from_pretrained(model_name)
        self.ner = pipeline(
            "ner",
            model=self.model,
            tokenizer=self.tokenizer,
            aggregation_strategy="first"
        )
        self.seg = pysbd.Segmenter(language="en", clean=False)

    def __call__(self, text: str) -> dict:
        """
        Extract entities from clinical text.

        Args:
            text: cleaned clinical text (run PHI removal first)

        Returns:
            {"problem": [{"text": "...", "score": 0.99}, ...],
             "treatment": [...],
             "test": [...]}
        """
        # Split into chunks that fit the 512 token limit
        chunks = self._chunk_text(text)

        # Run NER on each chunk
        merged = {}
        for chunk in chunks:
            for ent in self.ner(chunk):
                word = self._fix_word(ent["word"])
                if not word:
                    continue
                label = ent["entity_group"]
                if label not in merged:
                    merged[label] = []
                merged[label].append({
                    "text": word,
                    "score": round(float(ent["score"]), 3)
                })

        # Deduplicate same text under same label
        for label in merged:
            seen = set()
            deduped = []
            for ent in merged[label]:
                if ent["text"] not in seen:
                    seen.add(ent["text"])
                    deduped.append(ent)
            merged[label] = deduped

        return merged

    def _chunk_text(self, text: str) -> list:
        """Split text into chunks of ~480 tokens using sentence boundaries."""
        chunks, current, count = [], [], 0
        for sent in self.seg.segment(text):
            n = self.tokenizer(sent, return_tensors="pt")["input_ids"].shape[1]
            if count + n > 480:
                chunks.append(" ".join(current))
                current, count = [], 0
            current.append(sent)
            count += n
        if current:
            chunks.append(" ".join(current))
        return chunks

    def _fix_word(self, word: str) -> str:
        """Clean up subword artifacts and noise."""
        word = word.strip()
        word = re.sub(r'\s*##', '', word)       # remove ## subword markers
        word = re.sub(r'\s+', ' ', word)         # collapse spaces
        return word if len(word) > 1 else ""     # drop single-char noise
