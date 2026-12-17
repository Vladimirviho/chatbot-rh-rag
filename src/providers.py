"""Appels aux modèles de langage via l'API compatible OpenAI.

Un seul client (openai) sert pour tous les fournisseurs : seuls l'adresse, la clé et le
nom du modèle changent. Les erreurs sont traduites en messages clairs en français.
"""
import time
from dataclasses import dataclass
from typing import Iterator

import openai
from openai import OpenAI

from .config import PROVIDERS, Provider, get_api_key

# Un modèle local sur CPU peut être lent (surtout au premier appel : chargement du modèle).
DEFAULT_TIMEOUT = 120.0


class ProviderError(Exception):
    """Erreur lisible renvoyée par un fournisseur.

    kind : no_key | auth | permission | quota | model | connexion | timeout | requete | serveur | autre
    """

    def __init__(self, kind: str, message: str):
        super().__init__(message)
        self.kind = kind
        self.message = message


@dataclass
class Result:
    """Résultat d'un appel : soit un texte, soit une erreur (jamais les deux)."""

    provider: str
    model: str
    text: str = ""
    latency: float = 0.0              # durée de l'appel en secondes
    prompt_tokens: int | None = None
    completion_tokens: int | None = None
    error_kind: str | None = None
    error: str | None = None

    @property
    def ok(self) -> bool:
        return self.error is None


def translate_error(exc: Exception, provider: Provider) -> ProviderError:
    """Transforme une exception du client openai en ProviderError compréhensible."""
    label = provider.label
    if isinstance(exc, ProviderError):
        return exc
    if isinstance(exc, openai.AuthenticationError):
        return ProviderError("auth", f"{label} : clé API refusée (401). Vérifie la clé dans le .env.")
    if isinstance(exc, openai.PermissionDeniedError):
        return ProviderError(
            "permission",
            f"{label} : accès refusé (403). Le projet ou la région n'a peut-être pas accès à ce modèle.",
        )
    if isinstance(exc, openai.RateLimitError):
        return ProviderError(
            "quota",
            f"{label} : limite de requêtes atteinte (429). Attends un peu ou change de modèle.",
        )
    if isinstance(exc, openai.NotFoundError):
        return ProviderError(
            "model",
            f"{label} : modèle introuvable (404). Change le nom du modèle (ex. variable *_MODEL du .env).",
        )
    if isinstance(exc, openai.APITimeoutError):
        return ProviderError("timeout", f"{label} : délai dépassé. Le modèle est trop lent ou indisponible.")
    if isinstance(exc, openai.APIConnectionError):
        if provider.local:
            return ProviderError(
                "connexion",
                f"{label} : connexion impossible. Ollama est-il lancé ? (ouvre l'application Ollama ou tape `ollama serve`)",
            )
        return ProviderError("connexion", f"{label} : connexion impossible. Vérifie ta connexion Internet.")
    if isinstance(exc, openai.BadRequestError):
        return ProviderError("requete", f"{label} : requête refusée (400) : {_short(exc)}")
    if isinstance(exc, openai.InternalServerError):
        return ProviderError("serveur", f"{label} : erreur côté serveur ({exc.status_code}). Réessaie plus tard.")
    if isinstance(exc, openai.APIStatusError):
        return ProviderError("autre", f"{label} : erreur HTTP {exc.status_code} : {_short(exc)}")
    return ProviderError("autre", f"{label} : erreur inattendue : {_short(exc)}")


def _short(exc: Exception, limit: int = 200) -> str:
    text = str(exc).replace("\n", " ")
    return text if len(text) <= limit else text[:limit] + "..."


def get_client(name: str, timeout: float = DEFAULT_TIMEOUT) -> OpenAI:
    """Crée un client pour le fournisseur demandé. Lève ProviderError si la clé manque."""
    provider = PROVIDERS[name]
    key = get_api_key(provider)
    if key is None:
        raise ProviderError("no_key", f"{provider.label} : la variable {provider.key_env} est absente du .env.")
    # max_retries=0 : on gère nous-mêmes les erreurs (quota, secours) au lieu d'attendre en silence.
    return OpenAI(base_url=provider.base_url, api_key=key, timeout=timeout, max_retries=0)


def has_key(name: str) -> bool:
    return get_api_key(PROVIDERS[name]) is not None


def list_models(name: str, timeout: float = 20.0) -> list[str]:
    """Liste les identifiants de modèles proposés par le fournisseur."""
    provider = PROVIDERS[name]
    try:
        client = get_client(name, timeout=timeout)
        ids = sorted(m.id for m in client.models.list())
    except Exception as exc:  # noqa: BLE001 - on traduit toutes les erreurs
        raise translate_error(exc, provider) from exc
    # Gemini renvoie des identifiants préfixés par "models/" : on les retire.
    return [i.removeprefix("models/") for i in ids]


def resolve_model(name: str, available: list[str] | None = None) -> str:
    """Choisit le modèle à utiliser pour un fournisseur.

    - le modèle configuré (variable *_MODEL ou valeur par défaut) s'il est disponible ;
    - sinon, pour Ollama : le premier modèle installé ;
    - sinon, pour OpenRouter : le premier modèle gratuit (":free").
    """
    provider = PROVIDERS[name]
    wanted = provider.default_model
    if available is None:
        try:
            available = list_models(name)
        except ProviderError:
            return wanted  # on ne peut pas vérifier : on garde le choix configuré
    if wanted and wanted in available:
        return wanted
    if name == "ollama" and available:
        return available[0]
    if name == "openrouter":
        free = [m for m in available if m.endswith(":free")]
        if free:
            return free[0]
    return wanted


def chat(
    provider: str,
    model: str,
    messages: list[dict],
    temperature: float = 0.7,
    max_tokens: int = 512,
    timeout: float = DEFAULT_TIMEOUT,
    json_mode: bool = False,
) -> Result:
    """Envoie une conversation à un modèle et renvoie un Result (ne lève jamais d'exception)."""
    prov = PROVIDERS[provider]
    result = Result(provider=provider, model=model)
    start = time.perf_counter()
    try:
        client = get_client(provider, timeout=timeout)
        kwargs = {}
        if json_mode:
            kwargs["response_format"] = {"type": "json_object"}
        response = client.chat.completions.create(
            model=model,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
            **kwargs,
        )
        result.text = (response.choices[0].message.content or "").strip()
        if response.usage:
            result.prompt_tokens = response.usage.prompt_tokens
            result.completion_tokens = response.usage.completion_tokens
    except Exception as exc:  # noqa: BLE001
        err = translate_error(exc, prov)
        result.error_kind, result.error = err.kind, err.message
    result.latency = time.perf_counter() - start
    return result


def stream_chat(
    provider: str,
    model: str,
    messages: list[dict],
    temperature: float = 0.7,
    max_tokens: int = 512,
    timeout: float = DEFAULT_TIMEOUT,
) -> Iterator[str]:
    """Renvoie la réponse morceau par morceau (streaming). Lève ProviderError en cas de problème."""
    prov = PROVIDERS[provider]
    try:
        client = get_client(provider, timeout=timeout)
        stream = client.chat.completions.create(
            model=model,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
            stream=True,
        )
        for chunk in stream:
            # Certains fournisseurs envoient un dernier morceau sans "choices" (statistiques).
            if not chunk.choices:
                continue
            piece = chunk.choices[0].delta.content
            if piece:
                yield piece
    except Exception as exc:  # noqa: BLE001
        raise translate_error(exc, prov) from exc