"""La chaîne RAG (LangChain) : question -> recherche des chunks -> prompt -> modèle -> réponse + sources."""
import re
import time
import unicodedata
from dataclasses import dataclass, field

from langchain_core.prompts import ChatPromptTemplate
from langchain_core.retrievers import BaseRetriever
from langchain_core.runnables import Runnable, RunnableLambda, RunnableParallel, RunnablePassthrough

from .providers import ProviderError, chat

REFUSAL_SENTENCE = "Je ne sais pas : cette information ne figure pas dans les documents RH."

SYSTEM_PROMPT = (
    "Tu es l'assistant RH de l'entreprise fictive Zenith Démo. Réponds en français, de façon brève et précise, "
    "en utilisant UNIQUEMENT le contexte fourni. N'invente rien et n'utilise pas tes connaissances générales. "
    f"Si le contexte ne contient pas la réponse, réponds exactement : « {REFUSAL_SENTENCE} » "
    "Quand tu réponds avec cette phrase, n'ajoute aucun nom de document. "
    "Sinon, indique à la fin de ta réponse les documents utilisés entre crochets, par exemple [01_conges_absences.md]."
)

PROMPT = ChatPromptTemplate.from_messages(
    [("system", SYSTEM_PROMPT), ("human", "Contexte :\n{context}\n\nQuestion : {question}")]
)

_ROLES = {"system": "system", "human": "user", "ai": "assistant"}


def format_docs(docs) -> str:
    """Assemble les chunks retrouvés en un seul bloc de contexte, chacun avec son document d'origine."""
    return "\n\n".join(f"[{d.metadata.get('source', '?')}]\n{d.page_content}" for d in docs)


def normalize(text: str) -> str:
    """Minuscules, apostrophes et espaces uniformisés pour comparer des textes."""
    text = unicodedata.normalize("NFKC", text).replace("\u00a0", " ").replace("\u2019", "'")
    return text.lower()


_TRAILING_CITATIONS = re.compile(r"(\s*\[[^\]]*\.md\])+\s*$")


def strip_citations(text: str) -> str:
    """Retire les noms de documents entre crochets en fin de texte."""
    return _TRAILING_CITATIONS.sub("", text).rstrip()


_REFUSAL_PATTERNS = [
    "je ne sais pas",
    "ne figure pas",
    "ne figurent pas",
    "pas d'information",
    "aucune information",
    "n'ai pas d'information",
    "ne trouve pas",
    "n'est pas mentionn",
    "ne dispose pas",
    "pas précisé",
    "pas indiqué",
]


def is_refusal(text: str) -> bool:
    """True si la réponse dit que l'information est absente des documents."""
    clean = normalize(text)
    return any(pattern in clean for pattern in _REFUSAL_PATTERNS)


@dataclass
class RagAnswer:
    question: str
    text: str = ""
    sources: list[dict] = field(default_factory=list)   # [{"source", "chunk_id", "snippet"}]
    latency: float = 0.0
    error: str | None = None

    @property
    def ok(self) -> bool:
        return self.error is None

    @property
    def refused(self) -> bool:
        return self.ok and is_refusal(self.text)

    @property
    def source_names(self) -> list[str]:
        return list(dict.fromkeys(s["source"] for s in self.sources))


def build_chain(
    retriever: BaseRetriever,
    provider: str,
    model: str,
    temperature: float = 0.0,
    max_tokens: int = 700,
    retries: int = 2,
    retry_wait: float = 8.0,
) -> Runnable:
    """Chaîne LangChain (LCEL) : le retriever et la question alimentent le prompt, puis le modèle répond.

    Le résultat est un dictionnaire : {"docs": chunks retrouvés, "question": ..., "answer": {"text", "error"}}.
    En cas de quota dépassé (429), l'appel est retenté `retries` fois après une attente croissante.
    L'erreur est rangée dans le résultat (et non levée) pour que les sources retrouvées restent disponibles.
    """

    def call_llm(prompt_value) -> dict:
        messages = [{"role": _ROLES.get(m.type, "user"), "content": m.content} for m in prompt_value.to_messages()]
        result = None
        for attempt in range(retries + 1):
            result = chat(provider, model, messages, temperature, max_tokens)
            if result.ok:
                if result.text.strip():
                    return {"text": result.text, "error": None}
                return {
                    "text": "",
                    "error": f"{provider} ({model}) a renvoyé une réponse vide : essaie un autre modèle "
                    "ou une longueur maximale plus grande.",
                }
            if result.error_kind != "quota" or attempt == retries:
                break
            time.sleep(retry_wait * (attempt + 1))
        return {"text": "", "error": result.error}

    answer = (
        RunnableLambda(lambda x: {"context": format_docs(x["docs"]), "question": x["question"]})
        | PROMPT
        | RunnableLambda(call_llm)
    )
    return RunnableParallel(docs=retriever, question=RunnablePassthrough()) | RunnablePassthrough.assign(answer=answer)


def retrieve(retriever: BaseRetriever, question: str) -> list[dict]:
    """Recherche seule (sans modèle) : renvoie les sources retrouvées."""
    return [_source_info(d) for d in retriever.invoke(question)]


def _source_info(doc) -> dict:
    return {
        "source": doc.metadata.get("source", "?"),
        "chunk_id": doc.metadata.get("chunk_id", "?"),
        "snippet": doc.page_content,
    }


def ask(chain: Runnable, question: str) -> RagAnswer:
    """Pose une question à la chaîne. Ne lève jamais d'exception : une erreur est rangée dans la réponse."""
    start = time.perf_counter()
    answer = RagAnswer(question=question)
    try:
        output = chain.invoke(question)
        answer.sources = [_source_info(d) for d in output["docs"]]  # gardées même si le modèle échoue
        llm = output["answer"]
        if llm["error"]:
            answer.error = llm["error"]
        else:
            answer.text = llm["text"].strip()
            if is_refusal(answer.text):
                answer.text = strip_citations(answer.text)  # un refus ne doit pas afficher de fausses sources
    except ProviderError as err:
        answer.error = err.message
    except Exception as exc:  # noqa: BLE001
        answer.error = f"Erreur inattendue : {exc}"
    answer.latency = time.perf_counter() - start
    return answer