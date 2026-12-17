"""Bases vectorielles : ChromaDB, FAISS et Qdrant derrière une interface commune.

Chaque base sait se construire à partir de chunks, se sauvegarder sur disque, se recharger,
et fournir un `retriever` (l'objet qui renvoie les chunks les plus proches d'une question).
"""
import json
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from langchain_core.callbacks import CallbackManagerForRetrieverRun
from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings
from langchain_core.retrievers import BaseRetriever
from pydantic import ConfigDict

KINDS = ("chroma", "faiss", "qdrant")
COLLECTION = "rh_docs"


class FaissRetriever(BaseRetriever):
    """Retriever FAISS écrit à la main : FAISS est une bibliothèque de recherche, pas une base de données."""

    model_config = ConfigDict(arbitrary_types_allowed=True)

    index: Any
    docs: list[Document]
    embeddings: Any
    k: int = 4

    def _get_relevant_documents(self, query: str, *, run_manager: CallbackManagerForRetrieverRun) -> list[Document]:
        import faiss
        import numpy as np

        vector = np.array([self.embeddings.embed_query(query)], dtype="float32")
        faiss.normalize_L2(vector)
        _, ids = self.index.search(vector, min(self.k, len(self.docs)))
        return [self.docs[i] for i in ids[0] if i >= 0]


@dataclass
class Index:
    """Une base vectorielle prête à interroger."""

    kind: str
    store: Any
    n_chunks: int

    def retriever(self, k: int = 4) -> BaseRetriever:
        if self.kind == "faiss":
            retriever = self.store
            return retriever.model_copy(update={"k": k})
        return self.store.as_retriever(search_kwargs={"k": k})


def _check_kind(kind: str) -> None:
    if kind not in KINDS:
        raise ValueError(f"Base inconnue : '{kind}' (choix : {', '.join(KINDS)})")


# ----------------------------------------------------------------------------- FAISS
def _faiss_build(chunks: list[Document], embeddings: Embeddings) -> FaissRetriever:
    try:
        import faiss
        import numpy as np
    except ImportError as exc:
        raise ImportError("FAISS n'est pas installé : pip install faiss-cpu") from exc
    vectors = np.array(embeddings.embed_documents([c.page_content for c in chunks]), dtype="float32")
    faiss.normalize_L2(vectors)  # produit scalaire sur vecteurs normalisés = similarité cosinus
    index = faiss.IndexFlatIP(vectors.shape[1])
    index.add(vectors)
    return FaissRetriever(index=index, docs=chunks, embeddings=embeddings)


def _faiss_save(retriever: FaissRetriever, directory: Path) -> None:
    import faiss

    faiss.write_index(retriever.index, str(directory / "index.faiss"))
    payload = [{"page_content": d.page_content, "metadata": d.metadata} for d in retriever.docs]
    (directory / "docs.json").write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")


def _faiss_load(directory: Path, embeddings: Embeddings) -> FaissRetriever:
    import faiss

    index = faiss.read_index(str(directory / "index.faiss"))
    payload = json.loads((directory / "docs.json").read_text(encoding="utf-8"))
    docs = [Document(page_content=p["page_content"], metadata=p["metadata"]) for p in payload]
    return FaissRetriever(index=index, docs=docs, embeddings=embeddings)


# ----------------------------------------------------------------------------- construction / chargement
def build_index(kind: str, chunks: list[Document], embeddings: Embeddings, persist_dir: str | None = None) -> Index:
    """Construit une base à partir des chunks. Sans `persist_dir`, elle reste en mémoire."""
    _check_kind(kind)
    directory = Path(persist_dir) if persist_dir else None
    if directory:
        directory.mkdir(parents=True, exist_ok=True)
    unique = f"{COLLECTION}_{uuid.uuid4().hex[:8]}"  # évite de mélanger deux constructions en mémoire

    if kind == "chroma":
        from langchain_chroma import Chroma

        store = Chroma.from_documents(
            chunks,
            embeddings,
            collection_name=COLLECTION if directory else unique,
            persist_directory=str(directory) if directory else None,
        )
    elif kind == "qdrant":
        from langchain_qdrant import QdrantVectorStore

        kwargs = {"path": str(directory)} if directory else {"location": ":memory:"}
        store = QdrantVectorStore.from_documents(
            chunks, embeddings, collection_name=COLLECTION if directory else unique, **kwargs
        )
    else:
        store = _faiss_build(chunks, embeddings)
        if directory:
            _faiss_save(store, directory)
    return Index(kind, store, len(chunks))


def load_index(kind: str, embeddings: Embeddings, persist_dir: str) -> Index:
    """Recharge une base sauvegardée par `build_index`."""
    _check_kind(kind)
    directory = Path(persist_dir)
    if not directory.exists():
        raise FileNotFoundError(f"Index introuvable : {directory}. Construis-le d'abord avec la commande `index`.")

    if kind == "chroma":
        from langchain_chroma import Chroma

        store = Chroma(collection_name=COLLECTION, embedding_function=embeddings, persist_directory=str(directory))
        n_chunks = store._collection.count()
    elif kind == "qdrant":
        from langchain_qdrant import QdrantVectorStore

        store = QdrantVectorStore.from_existing_collection(
            embedding=embeddings, collection_name=COLLECTION, path=str(directory)
        )
        n_chunks = store.client.count(COLLECTION).count
    else:
        store = _faiss_load(directory, embeddings)
        n_chunks = len(store.docs)
    return Index(kind, store, n_chunks)