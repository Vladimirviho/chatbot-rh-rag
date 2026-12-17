"""Embeddings : Ollama (modèle local multilingue) ou mode "hash" (sans modèle, pour tester).

Un embedding transforme un texte en liste de nombres. Le MÊME modèle doit servir pour indexer
les documents et pour interroger : sinon la recherche ne fonctionne pas.
"""
import hashlib
import json
import math
import os
import re
import unicodedata
from pathlib import Path

from langchain_core.embeddings import Embeddings

from .config import PROVIDERS
from .providers import ProviderError, get_client, translate_error

DEFAULT_BACKEND = "ollama"
DEFAULT_OLLAMA_MODEL = "bge-m3"   # modèle multilingue, adapté au français (à télécharger avec ollama pull)
CACHE_DIR = Path("index")


def embedding_settings(backend: str | None = None, model: str | None = None) -> tuple[str, str]:
    """Renvoie (backend, modèle) : arguments d'abord, puis variables du .env, puis valeurs par défaut."""
    backend = (backend or os.getenv("EMBEDDING_BACKEND", "").strip() or DEFAULT_BACKEND).lower()
    if backend == "hash":
        return "hash", "hash"
    if backend != "ollama":
        raise ValueError(f"Backend d'embeddings inconnu : '{backend}' (choix : ollama, hash)")
    model = model or os.getenv("EMBEDDING_MODEL", "").strip() or DEFAULT_OLLAMA_MODEL
    return "ollama", model


def _normalize(vector: list[float]) -> list[float]:
    """Vecteur de norme 1 : l'ordre des résultats est alors le même pour toutes les mesures de distance."""
    norm = math.sqrt(sum(x * x for x in vector)) or 1.0
    return [x / norm for x in vector]


class OllamaEmbeddings(Embeddings):
    """Embeddings calculés par un modèle installé dans Ollama (API compatible OpenAI)."""

    def __init__(self, model: str, batch_size: int = 16, timeout: float = 300.0):
        self.model = model
        self.batch_size = batch_size
        self.timeout = timeout

    def _embed_batch(self, texts: list[str]) -> list[list[float]]:
        try:
            client = get_client("ollama", timeout=self.timeout)
            response = client.embeddings.create(model=self.model, input=texts, encoding_format="float")
        except Exception as exc:  # noqa: BLE001
            err = translate_error(exc, PROVIDERS["ollama"])
            if err.kind == "model":
                raise ProviderError(
                    "model",
                    f"Le modèle d'embeddings '{self.model}' n'est pas installé dans Ollama. "
                    f"Télécharge-le avec : ollama pull {self.model}",
                ) from exc
            raise err from exc
        return [_normalize(item.embedding) for item in response.data]

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        vectors: list[list[float]] = []
        for start in range(0, len(texts), self.batch_size):
            vectors.extend(self._embed_batch(texts[start : start + self.batch_size]))
        return vectors

    def embed_query(self, text: str) -> list[float]:
        return self._embed_batch([text])[0]


class HashEmbeddings(Embeddings):
    """Faux modèle pour tester sans Ollama (EMBEDDING_BACKEND=hash).

    Il compte les mots (sans accents, en minuscules) : la recherche est purement lexicale,
    donc moins bonne qu'un vrai modèle. Il sert seulement à vérifier que le programme fonctionne.
    """

    DIMENSIONS = 512

    @staticmethod
    def _words(text: str) -> list[str]:
        plain = unicodedata.normalize("NFKD", text.lower())
        plain = "".join(c for c in plain if not unicodedata.combining(c))
        return re.findall(r"[a-z0-9]+", plain)

    def _embed(self, text: str) -> list[float]:
        vector = [0.0] * self.DIMENSIONS
        for word in self._words(text):
            vector[int(hashlib.md5(word.encode()).hexdigest(), 16) % self.DIMENSIONS] += 1.0
        return _normalize(vector)

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [self._embed(t) for t in texts]

    def embed_query(self, text: str) -> list[float]:
        return self._embed(text)


class CachedEmbeddings(Embeddings):
    """Garde sur disque les embeddings déjà calculés : un texte identique n'est jamais recalculé.

    Utile pour comparer plusieurs bases ou plusieurs tailles de chunks sans refaire tous les calculs.
    """

    def __init__(self, inner: Embeddings, path: Path):
        self.inner = inner
        self.path = Path(path)
        self.cache: dict[str, list[float]] = {}
        if self.path.exists():
            self.cache = json.loads(self.path.read_text(encoding="utf-8"))

    @staticmethod
    def _key(text: str) -> str:
        return hashlib.sha1(text.encode("utf-8")).hexdigest()

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        missing = list(dict.fromkeys(t for t in texts if self._key(t) not in self.cache))
        if missing:
            for text, vector in zip(missing, self.inner.embed_documents(missing)):
                self.cache[self._key(text)] = vector
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self.path.write_text(json.dumps(self.cache), encoding="utf-8")
        return [self.cache[self._key(t)] for t in texts]

    def embed_query(self, text: str) -> list[float]:
        return self.embed_documents([text])[0]


def get_embeddings(backend: str | None = None, model: str | None = None) -> Embeddings:
    backend, model = embedding_settings(backend, model)
    if backend == "hash":
        return HashEmbeddings()
    name = re.sub(r"[^a-zA-Z0-9_.-]+", "-", f"{backend}_{model}")
    return CachedEmbeddings(OllamaEmbeddings(model), CACHE_DIR / f"embeddings_{name}.json")