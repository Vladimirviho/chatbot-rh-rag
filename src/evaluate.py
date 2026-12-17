"""Évaluation : recherche (bonnes sources retrouvées ?) et réponses (justes ? refus corrects ?)."""
import json
import re
import time
from pathlib import Path

from .rag import RagAnswer, ask, normalize, retrieve


def load_questions(path: str = "eval/questions.json") -> list[dict]:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _found(alternative: str, clean_text: str) -> bool:
    """Cherche une forme dans le texte. Un nombre doit apparaître en entier ("14" ne doit pas valider "140")."""
    alt = normalize(alternative)
    start = r"(?<!\d)" if alt[0].isdigit() else ""
    end = r"(?!\d)" if alt[-1].isdigit() else ""
    return re.search(start + re.escape(alt) + end, clean_text) is not None


def contains_expected(question: dict, text: str) -> bool:
    """Chaque groupe de `must_contain` doit apparaître (au moins une de ses formes) dans la réponse."""
    clean = normalize(text)
    return all(any(_found(alt, clean) for alt in group) for group in question["must_contain"])


# ----------------------------------------------------------------------------- recherche seule
def evaluate_retrieval(retriever, questions: list[dict]) -> dict:
    """Pour chaque question qui a une réponse : tous les documents attendus sont-ils parmi les chunks retrouvés ?

    Aucune requête au modèle n'est envoyée : on ne consomme pas de quota.
    """
    answerable = [q for q in questions if q["answerable"]]
    hits = 0
    misses = []
    for q in answerable:
        found = {s["source"] for s in retrieve(retriever, q["question"])}
        if set(q["sources"]) <= found:
            hits += 1
        else:
            misses.append(q["id"])
    return {"hit_rate": hits / len(answerable), "hits": hits, "total": len(answerable), "misses": misses}


# ----------------------------------------------------------------------------- chaîne complète
def evaluate_chain(chain, questions: list[dict], pause: float = 0.0) -> tuple[list[dict], dict]:
    """Pose toutes les questions à la chaîne RAG (une requête au modèle par question).

    pause : secondes d'attente entre deux questions, pour ne pas dépasser le quota gratuit du fournisseur.
    """
    rows = []
    for number, q in enumerate(questions):
        if number and pause:
            time.sleep(pause)
        answer: RagAnswer = ask(chain, q["question"])
        row = {
            "id": q["id"],
            "type": q["type"],
            "question": q["question"],
            "answerable": q["answerable"],
            "answer": answer.text if answer.ok else "",
            "error": answer.error,
            "latency": round(answer.latency, 1),
            "retrieved": answer.source_names,
        }
        if q["answerable"]:
            row["hit"] = set(q["sources"]) <= set(answer.source_names)
            row["correct"] = answer.ok and not answer.refused and contains_expected(q, answer.text)
        else:
            row["correct"] = answer.ok and answer.refused  # bon comportement : refuser
        rows.append(row)
    return rows, summarize(rows)


def summarize(rows: list[dict]) -> dict:
    answerable = [r for r in rows if r["answerable"]]
    out_of_corpus = [r for r in rows if not r["answerable"]]
    done = [r for r in rows if not r["error"]]
    return {
        "questions": len(rows),
        "errors": sum(1 for r in rows if r["error"]),
        "accuracy": sum(r["correct"] for r in answerable) / len(answerable) if answerable else None,
        "correct_answers": sum(r["correct"] for r in answerable),
        "answerable": len(answerable),
        "hit_rate": sum(r.get("hit", False) for r in answerable) / len(answerable) if answerable else None,
        "correct_refusals": sum(r["correct"] for r in out_of_corpus),
        "out_of_corpus": len(out_of_corpus),
        "avg_latency": sum(r["latency"] for r in done) / len(done) if done else None,
    }


def format_report(rows: list[dict], summary: dict, title: str) -> str:
    """Rapport Markdown : résumé chiffré, puis le détail question par question."""
    pct = lambda value: "n/a" if value is None else f"{value:.0%}"  # noqa: E731
    lines = [
        f"# {title}",
        "",
        f"- Bonnes réponses : {summary['correct_answers']}/{summary['answerable']} ({pct(summary['accuracy'])})",
        f"- Refus corrects sur les questions hors corpus : {summary['correct_refusals']}/{summary['out_of_corpus']}",
        f"- Bonnes sources retrouvées : {pct(summary['hit_rate'])}",
        f"- Latence moyenne : {summary['avg_latency']:.1f} s" if summary["avg_latency"] is not None else "- Latence : n/a",
        f"- Erreurs d'appel : {summary['errors']}",
        "",
        "| # | Type | Résultat | Sources retrouvées | Latence (s) |",
        "|---|---|---|---|---|",
    ]
    for r in rows:
        status = "erreur" if r["error"] else ("OK" if r["correct"] else "ÉCHEC")
        lines.append(f"| {r['id']} | {r['type']} | {status} | {', '.join(r['retrieved'])} | {r['latency']} |")
    lines += ["", "## Détail", ""]
    for r in rows:
        lines.append(f"**{r['id']}. {r['question']}**  ")
        lines.append(f"{r['answer'] or r['error']}")
        lines.append("")
    return "\n".join(lines)