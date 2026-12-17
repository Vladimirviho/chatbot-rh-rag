"""Outil en ligne de commande du chatbot RH (RAG).

Commandes :
  python rag_cli.py check                      vérifie les embeddings (Ollama ou mode "hash")
  python rag_cli.py index                      construit et sauvegarde l'index vectoriel
  python rag_cli.py ask "Ta question"          pose une question au chatbot
  python rag_cli.py eval                       évalue le chatbot sur les questions de eval/questions.json (option --retrieval-only, --pause)
  python rag_cli.py compare                    compare tailles de chunks et bases vectorielles (sans appeler le modèle)

Options communes : --store chroma|faiss|qdrant  --chunk-size 500  --overlap 50  --k 4
                   --backend ollama|hash  --embedding-model bge-m3  --provider groq  --model <nom>
"""
import argparse
import re
import sys
import time
from pathlib import Path

from src.config import PROVIDERS
from src.embeddings import embedding_settings, get_embeddings
from src.evaluate import evaluate_chain, evaluate_retrieval, format_report, load_questions
from src.loaders import load_documents, split_documents
from src.providers import ProviderError, has_key, list_models
from src.rag import ask, build_chain
from src.stores import KINDS, build_index, load_index


def index_dir(args) -> str:
    """Dossier de l'index : le nom contient tous les paramètres qui le définissent."""
    backend, model = embedding_settings(args.backend, args.embedding_model)
    name = f"{args.store}_{backend}_{model}_{args.chunk_size}_{args.overlap}"
    return str(Path("index") / re.sub(r"[^a-zA-Z0-9_.-]+", "-", name))


def resolve_llm(args) -> tuple[str, str]:
    """Fournisseur et modèle utilisés pour répondre (par défaut ceux du .env)."""
    provider = args.provider
    if provider not in PROVIDERS:
        raise SystemExit(f"Fournisseur inconnu : {provider} (choix : {', '.join(PROVIDERS)})")
    if not has_key(provider):
        raise SystemExit(f"Clé absente pour {PROVIDERS[provider].label} : vérifie le .env")
    model = args.model or PROVIDERS[provider].default_model
    if not model:
        raise SystemExit(f"Aucun modèle pour {provider} : ajoute {provider.upper()}_MODEL dans le .env ou utilise --model")
    return provider, model


def open_retriever(args):
    embeddings = get_embeddings(args.backend, args.embedding_model)
    index = load_index(args.store, embeddings, index_dir(args))
    return index.retriever(args.k), index


# ----------------------------------------------------------------------------- commandes
def cmd_check(args) -> int:
    backend, model = embedding_settings(args.backend, args.embedding_model)
    print(f"Backend d'embeddings : {backend}" + (f" | modèle : {model}" if backend == "ollama" else ""))
    if backend == "ollama":
        try:
            installed = list_models("ollama")
        except ProviderError as err:
            print(f"[ERREUR] {err.message}")
            return 1
        names = {m.split(":")[0] for m in installed} | set(installed)
        if model not in names:
            print(f"[ERREUR] '{model}' n'est pas installé dans Ollama. Modèles présents : {', '.join(installed) or 'aucun'}")
            print(f"         Télécharge-le avec : ollama pull {model}")
            return 1
        print(f"[OK] '{model}' est installé dans Ollama")
    embeddings = get_embeddings(args.backend, args.embedding_model)
    sentences = ["Combien de jours de télétravail par semaine ?", "Le télétravail est limité à 2 jours par semaine."]
    start = time.perf_counter()
    try:
        vectors = [embeddings.embed_query(s) for s in sentences]
    except ProviderError as err:
        print(f"[ERREUR] {err.message}")
        return 1
    elapsed = time.perf_counter() - start
    cosine = sum(a * b for a, b in zip(*vectors)) / (sum(a * a for a in vectors[0]) ** 0.5 * sum(b * b for b in vectors[1]) ** 0.5)
    print(f"[OK] vecteurs de dimension {len(vectors[0])} calculés en {elapsed:.1f} s")
    print(f"     similarité entre une question et sa phrase-réponse : {cosine:.2f} (proche de 1 = très proche)")
    return 0


def cmd_index(args) -> int:
    embeddings = get_embeddings(args.backend, args.embedding_model)
    documents = load_documents(args.docs)
    chunks = split_documents(documents, args.chunk_size, args.overlap)
    print(f"{len(documents)} documents -> {len(chunks)} chunks (taille {args.chunk_size}, chevauchement {args.overlap})")
    start = time.perf_counter()
    try:
        build_index(args.store, chunks, embeddings, persist_dir=index_dir(args))
    except ProviderError as err:
        print(f"[ERREUR] {err.message}")
        return 1
    print(f"[OK] index '{args.store}' construit en {time.perf_counter() - start:.1f} s dans {index_dir(args)}")
    return 0


def cmd_ask(args) -> int:
    provider, model = resolve_llm(args)
    retriever, _ = open_retriever(args)
    chain = build_chain(retriever, provider, model)
    answer = ask(chain, args.question)
    if not answer.ok:
        print(f"[ERREUR] {answer.error}")
        return 1
    print(f"\n{answer.text}\n")
    print(f"({PROVIDERS[provider].label} · {model} · {answer.latency:.1f} s" + (" · refus" if answer.refused else "") + ")")
    print("Sources retrouvées :")
    for source in answer.sources:
        print(f"  - {source['chunk_id']}")
        if args.show_chunks:
            print("    " + source["snippet"].replace("\n", "\n    "))
    return 0


def cmd_eval(args) -> int:
    questions = load_questions(args.questions)
    retriever, _ = open_retriever(args)
    if args.retrieval_only:
        result = evaluate_retrieval(retriever, questions)
        print(f"Bonnes sources retrouvées : {result['hits']}/{result['total']} ({result['hit_rate']:.0%})")
        if result["misses"]:
            print(f"Questions ratées : {result['misses']}")
        return 0
    provider, model = resolve_llm(args)
    chain = build_chain(retriever, provider, model)
    print(f"{len(questions)} questions envoyées à {PROVIDERS[provider].label} ({model}), une par une...")
    rows, summary = evaluate_chain(chain, questions, pause=args.pause)
    title = f"Évaluation : {index_dir(args)} | {provider} {model} | k={args.k}"
    report = format_report(rows, summary, title)
    Path("results").mkdir(exist_ok=True)
    out = Path("results") / f"eval_{Path(index_dir(args)).name}_{provider}_k{args.k}.md"
    out.write_text(report, encoding="utf-8")
    print(report.split("| # |")[0])
    print(f"Rapport complet : {out}")
    return 0


def cmd_compare(args) -> int:
    questions = load_questions(args.questions)
    embeddings = get_embeddings(args.backend, args.embedding_model)
    documents = load_documents(args.docs)
    rows = []
    print("Comparaison de la recherche (aucune requête au modèle de langage)...")
    for chunk_size in args.chunk_sizes:
        overlap = max(10, chunk_size // 10)
        chunks = split_documents(documents, chunk_size, overlap)
        for store in args.stores:
            try:
                index = build_index(store, chunks, embeddings)
            except ProviderError as err:
                print(f"[ERREUR] {err.message}")
                return 1
            except ImportError as err:
                print(f"[ATTENTION] {store} ignoré : {err}")
                continue
            for k in args.ks:
                result = evaluate_retrieval(index.retriever(k), questions)
                rows.append((chunk_size, len(chunks), store, k, result["hits"], result["total"]))
                print(f"  taille {chunk_size:>4} | {store:<7} | k={k} -> {result['hits']}/{result['total']}")
    backend, model = embedding_settings(args.backend, args.embedding_model)
    lines = [
        f"# Comparaison de la recherche ({backend}, {model})",
        "",
        "Part des questions pour lesquelles tous les documents attendus figurent parmi les chunks retrouvés.",
        "",
        "| Taille des chunks | Nombre de chunks | Base | k | Bonnes sources |",
        "|---|---|---|---|---|",
    ]
    for chunk_size, n_chunks, store, k, hits, total in rows:
        lines.append(f"| {chunk_size} | {n_chunks} | {store} | {k} | {hits}/{total} ({hits / total:.0%}) |")
    Path("results").mkdir(exist_ok=True)
    out = Path("results") / f"comparaison_recherche_{backend}_{re.sub(r'[^a-zA-Z0-9_.-]+', '-', model)}.md"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"\nTableau enregistré dans {out}")
    return 0


# ----------------------------------------------------------------------------- arguments
def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Chatbot RH (RAG)", formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)

    def common(p, llm=False):
        p.add_argument("--store", choices=KINDS, default="chroma")
        p.add_argument("--chunk-size", type=int, default=500)
        p.add_argument("--overlap", type=int, default=50)
        p.add_argument("--k", type=int, default=4, help="nombre de chunks retrouvés")
        p.add_argument("--backend", choices=["ollama", "hash"], default=None)
        p.add_argument("--embedding-model", default=None)
        p.add_argument("--docs", default="data/docs")
        p.add_argument("--questions", default="eval/questions.json")
        if llm:
            p.add_argument("--provider", default="groq", help="ollama, groq, gemini ou openrouter")
            p.add_argument("--model", default=None)

    common(sub.add_parser("check", help="vérifie les embeddings"))
    common(sub.add_parser("index", help="construit l'index"))
    p_ask = sub.add_parser("ask", help="pose une question")
    common(p_ask, llm=True)
    p_ask.add_argument("question")
    p_ask.add_argument("--show-chunks", action="store_true", help="affiche le texte des chunks retrouvés")
    p_eval = sub.add_parser("eval", help="évalue le chatbot")
    common(p_eval, llm=True)
    p_eval.add_argument("--retrieval-only", action="store_true", help="évalue seulement la recherche (sans modèle)")
    p_eval.add_argument("--pause", type=float, default=2.0, help="secondes entre deux questions (quota gratuit)")
    p_cmp = sub.add_parser("compare", help="compare chunks et bases")
    common(p_cmp)
    p_cmp.add_argument("--chunk-sizes", type=int, nargs="+", default=[200, 500, 1000])
    p_cmp.add_argument("--stores", choices=KINDS, nargs="+", default=list(KINDS))
    p_cmp.add_argument("--ks", type=int, nargs="+", default=[1, 3, 5])
    return parser


def main() -> int:
    args = build_parser().parse_args()
    commands = {"check": cmd_check, "index": cmd_index, "ask": cmd_ask, "eval": cmd_eval, "compare": cmd_compare}
    try:
        return commands[args.command](args)
    except FileNotFoundError as err:
        print(f"[ERREUR] {err}")
        return 1


if __name__ == "__main__":
    sys.exit(main())