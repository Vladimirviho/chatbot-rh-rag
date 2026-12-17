"""LlamaIndex : même recherche que la chaîne LangChain, pour comparer les deux bibliothèques.

Aucun modèle de langage n'est appelé : on compare seulement la RECHERCHE (les bons documents
sont-ils retrouvés ?), avec les mêmes embeddings et les mêmes questions.

Usage :
    python llamaindex_demo.py
    python llamaindex_demo.py --chunk-size 80 --overlap 10 --k 4 --backend hash
Note : LlamaIndex mesure la taille des chunks en MOTS ici, LangChain en caractères (80 mots ~ 500 caractères).
"""
import argparse
import re
import sys
from pathlib import Path

from llama_index.core import Settings, SimpleDirectoryReader, VectorStoreIndex
from llama_index.core.base.embeddings.base import BaseEmbedding
from llama_index.core.node_parser import SentenceSplitter
from pydantic import PrivateAttr

from src.embeddings import embedding_settings, get_embeddings
from src.evaluate import evaluate_retrieval, load_questions
from src.loaders import load_documents, split_documents
from src.providers import ProviderError
from src.stores import build_index


class ProjectEmbedding(BaseEmbedding):
    """Adapte nos embeddings (Ollama ou hash) au format attendu par LlamaIndex."""

    _inner = PrivateAttr()

    def __init__(self, inner):
        super().__init__(model_name="embeddings-du-projet")
        self._inner = inner

    def _get_query_embedding(self, query: str) -> list[float]:
        return self._inner.embed_query(query)

    def _get_text_embedding(self, text: str) -> list[float]:
        return self._inner.embed_documents([text])[0]

    def _get_text_embeddings(self, texts: list[str]) -> list[list[float]]:
        return self._inner.embed_documents(texts)

    async def _aget_query_embedding(self, query: str) -> list[float]:
        return self._get_query_embedding(query)


def llamaindex_hit_rate(index: VectorStoreIndex, questions: list[dict], k: int) -> tuple[int, int, list[int]]:
    """Part des questions pour lesquelles tous les documents attendus sont parmi les k chunks retrouvés."""
    retriever = index.as_retriever(similarity_top_k=k)
    answerable = [q for q in questions if q["answerable"]]
    hits, misses = 0, []
    for q in answerable:
        found = {node.metadata.get("file_name") for node in retriever.retrieve(q["question"])}
        if set(q["sources"]) <= found:
            hits += 1
        else:
            misses.append(q["id"])
    return hits, len(answerable), misses


def main() -> int:
    parser = argparse.ArgumentParser(description="Comparaison LangChain / LlamaIndex (recherche seule)")
    parser.add_argument("--docs", default="data/docs")
    parser.add_argument("--questions", default="eval/questions.json")
    parser.add_argument("--chunk-size", type=int, default=80, help="taille des chunks LlamaIndex, en mots")
    parser.add_argument("--overlap", type=int, default=10, help="chevauchement LlamaIndex, en mots")
    parser.add_argument("--lc-chunk-size", type=int, default=500, help="taille des chunks LangChain, en caractères")
    parser.add_argument("--lc-overlap", type=int, default=50)
    parser.add_argument("--k", type=int, default=4)
    parser.add_argument("--backend", choices=["ollama", "hash"], default=None)
    parser.add_argument("--embedding-model", default=None)
    args = parser.parse_args()

    backend, model = embedding_settings(args.backend, args.embedding_model)
    embeddings = get_embeddings(args.backend, args.embedding_model)
    questions = load_questions(args.questions)
    print(f"Embeddings : {backend} ({model}) | k = {args.k}\n")

    try:
        # --- LlamaIndex : lecture, découpage et indexation avec ses propres outils
        Settings.embed_model = ProjectEmbedding(embeddings)
        documents = SimpleDirectoryReader(args.docs, required_exts=[".md"]).load_data()
        splitter = SentenceSplitter(
            chunk_size=args.chunk_size, chunk_overlap=args.overlap, tokenizer=lambda text: text.split()
        )
        index = VectorStoreIndex.from_documents(documents, transformations=[splitter])
        li_chunks = len(index.docstore.docs)
        li_hits, total, li_misses = llamaindex_hit_rate(index, questions, args.k)

        # --- LangChain : même recherche avec ChromaDB en mémoire
        lc_chunks = split_documents(load_documents(args.docs), args.lc_chunk_size, args.lc_overlap)
        lc_index = build_index("chroma", lc_chunks, embeddings)
        lc = evaluate_retrieval(lc_index.retriever(args.k), questions)
    except ProviderError as err:
        print(f"[ERREUR] {err.message}")
        return 1

    rows = [
        ("LlamaIndex", f"{args.chunk_size} mots (chevauchement {args.overlap})", li_chunks, li_hits, total, li_misses),
        ("LangChain + ChromaDB", f"{args.lc_chunk_size} caractères (chevauchement {args.lc_overlap})", len(lc_chunks), lc["hits"], lc["total"], lc["misses"]),
    ]
    lines = [
        f"# LlamaIndex et LangChain : comparaison de la recherche ({backend}, {model}, k={args.k})",
        "",
        "Part des questions pour lesquelles tous les documents attendus figurent parmi les chunks retrouvés.",
        "",
        "| Bibliothèque | Découpage | Chunks | Bonnes sources | Questions ratées |",
        "|---|---|---|---|---|",
    ]
    for name, cut, n_chunks, hits, total, misses in rows:
        lines.append(f"| {name} | {cut} | {n_chunks} | {hits}/{total} ({hits / total:.0%}) | {misses or '-'} |")
    report = "\n".join(lines)
    print(report)

    Path("results").mkdir(exist_ok=True)
    out = Path("results") / f"comparaison_langchain_llamaindex_{backend}_{re.sub(r'[^a-zA-Z0-9_.-]+', '-', model)}.md"
    out.write_text(report + "\n", encoding="utf-8")
    print(f"\nTableau enregistré dans {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())