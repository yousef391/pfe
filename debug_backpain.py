import json

data = json.load(open("hpo_terms.json", "r", encoding="utf-8"))

# Search for "back pain" related terms
matches = []
for t in data:
    all_text = [t["name"].lower()] + [s.lower() for s in t.get("exact_synonyms", [])]
    if any("back pain" in txt or "low back" in txt or "lumbago" in txt for txt in all_text):
        matches.append(t)

print(f"Found {len(matches)} HPO terms related to 'back pain':\n")
for t in matches:
    print(f"  {t['id']} | {t['name']}")
    if t["exact_synonyms"]:
        print(f"    Synonyms: {t['exact_synonyms']}")
    print()

# Also check what SapBERT thinks
print("=" * 50)
print("Now checking what SapBERT returns for 'chronic low back pain'...")
from step2.normalizer import SapBERTLinker

hpo_terms = json.load(open("hpo_terms.json", "r", encoding="utf-8"))
linker = SapBERTLinker(hpo_terms, similarity_threshold=0.0)  # threshold=0 to see ALL scores
result = linker.link("chronic low back pain", top_k=5)
print(f"\nTop 5 matches for 'chronic low back pain':")
for alt in result["alternatives"]:
    print(f"  {alt['id']} | {alt['name']} | score={alt['score']}")
