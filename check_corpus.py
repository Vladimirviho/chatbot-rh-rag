"""Vérifie le corpus RH et les questions d'évaluation (fichiers présents, JSON valide, réponses retrouvables)."""
import json
import sys
import unicodedata
from pathlib import Path

DOCS_DIR = Path("data/docs")
QUESTIONS = Path("eval/questions.json")


def normalize(text: str) -> str:
    """Minuscules, apostrophes et espaces insécables uniformisés pour comparer sans se tromper."""
    text = unicodedata.normalize("NFKC", text).replace("\u00a0", " ").replace("\u2019", "'")
    return text.lower()


def main() -> int:
    docs = {p.name: normalize(p.read_text(encoding="utf-8")) for p in sorted(DOCS_DIR.glob("*.md"))}
    print(f"{len(docs)} document(s) trouvé(s) :")
    for name, text in docs.items():
        print(f"  - {name} ({len(text.split())} mots)")
    if len(docs) != 7:
        print("[ATTENTION] 7 documents sont attendus.")

    questions = json.loads(QUESTIONS.read_text(encoding="utf-8"))
    problems = 0
    for q in questions:
        for source in q["sources"]:
            if source not in docs:
                print(f"[ERREUR] question {q['id']} : document introuvable : {source}")
                problems += 1
        if q["answerable"]:
            text = " ".join(docs.get(s, "") for s in q["sources"])
            for group in q["must_contain"]:
                if not any(normalize(alt) in text for alt in group):
                    print(f"[ERREUR] question {q['id']} : aucune de ces formes dans les sources : {group}")
                    problems += 1

    answerable = sum(q["answerable"] for q in questions)
    print(f"{len(questions)} question(s) : {answerable} avec réponse, {len(questions) - answerable} hors corpus.")
    if problems:
        print(f"{problems} problème(s) : un fichier a probablement été mal copié.")
        return 1
    print("[OK] Corpus et questions cohérents.")
    return 0


if __name__ == "__main__":
    sys.exit(main())