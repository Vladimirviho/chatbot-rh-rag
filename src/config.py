"""Configuration : liste des fournisseurs, adresses, clés API et modèles par défaut.

Tous les fournisseurs parlent le même format d'API (compatible OpenAI) :
pour en ajouter un, il suffit d'ajouter une entrée dans PROVIDERS.
Les clés ne sont jamais écrites dans le code : elles sont lues dans le fichier .env.
"""
import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()


def _env(name: str, default: str = "") -> str:
    """Lit une variable d'environnement (ou .env) et retire les espaces superflus."""
    return os.getenv(name, default).strip()


@dataclass(frozen=True)
class Provider:
    name: str               # identifiant interne (ex. "groq")
    label: str              # nom affiché
    base_url: str           # adresse de l'API compatible OpenAI
    key_env: str | None     # nom de la variable contenant la clé (None = pas de clé)
    default_model: str      # modèle utilisé si on n'en choisit pas ("" = choix automatique)
    local: bool = False     # True si le modèle tourne sur ta machine


PROVIDERS: dict[str, Provider] = {
    "ollama": Provider(
        name="ollama",
        label="Ollama (local)",
        base_url=_env("OLLAMA_BASE_URL", "http://localhost:11434/v1"),
        key_env=None,
        default_model=_env("OLLAMA_MODEL", "llama3.2:3b"),
        local=True,
    ),
    "groq": Provider(
        name="groq",
        label="Groq",
        base_url=_env("GROQ_BASE_URL", "https://api.groq.com/openai/v1"),
        key_env="GROQ_API_KEY",
        default_model=_env("GROQ_MODEL", "llama-3.1-8b-instant"),
    ),
    "gemini": Provider(
        name="gemini",
        label="Google Gemini",
        base_url=_env(
            "GEMINI_BASE_URL",
            "https://generativelanguage.googleapis.com/v1beta/openai/",
        ),
        key_env="GEMINI_API_KEY",
        default_model=_env("GEMINI_MODEL", "gemini-2.5-flash"),
    ),
    "openrouter": Provider(
        name="openrouter",
        label="OpenRouter (modèles :free)",
        base_url=_env("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1"),
        key_env="OPENROUTER_API_KEY",
        # Vide : le modèle est choisi automatiquement parmi les modèles ":free" disponibles.
        default_model=_env("OPENROUTER_MODEL", ""),
    ),
}


def get_api_key(provider: Provider) -> str | None:
    """Retourne la clé API du fournisseur, ou None si elle est absente."""
    if provider.key_env is None:
        return "ollama"  # Ollama n'a pas besoin de clé, mais le client en exige une valeur
    value = _env(provider.key_env)
    return value or None