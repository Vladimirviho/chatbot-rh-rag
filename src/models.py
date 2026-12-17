"""Choix des modèles à utiliser pour chaque fournisseur.

Les fournisseurs changent souvent leurs catalogues (modèles retirés, renommés, réservés à la
voix ou aux images...). Au lieu de s'appuyer sur un seul nom fixe, on garde une liste de
modèles candidats, classés du plus adapté au moins adapté, et on essaie dans l'ordre.
"""
import re

# Mots indiquant un modèle qui n'est pas un modèle de discussion (voix, image, sécurité...).
_NON_CHAT = re.compile(
    r"whisper|orpheus|guard|safeguard|tts|embed|image|imagen|veo|lyria|live|audio|"
    r"transcribe|aqa|robotics|computer-use|antigravity|deep-research|moderation|rerank",
    re.IGNORECASE,
)

# Groq : familles de modèles préférées, de la plus à la moins prioritaire.
_GROQ_PREFERENCES = ["llama-3.3", "llama-3.1", "gpt-oss-20b", "gpt-oss-120b", "qwen", "llama"]


def _preference_rank(model: str, patterns: list[str]) -> int:
    for position, pattern in enumerate(patterns):
        if pattern in model:
            return position
    return len(patterns)


def is_chat_model(model: str) -> bool:
    return not _NON_CHAT.search(model)


def candidate_models(name: str, available: list[str], wanted: str = "", limit: int = 5) -> list[str]:
    """Renvoie les modèles à essayer, dans l'ordre : le modèle voulu d'abord s'il existe."""
    usable = [m for m in available if is_chat_model(m)]

    if name == "openrouter":
        ranked = [m for m in usable if m.endswith(":free")]
    elif name == "groq":
        ranked = sorted(usable, key=lambda m: _preference_rank(m, _GROQ_PREFERENCES))
    elif name == "gemini":
        # Versions les plus récentes d'abord, puis : stable avant "preview/exp", "flash" avant le reste.
        newest_first = sorted(usable, reverse=True)
        ranked = sorted(
            newest_first,
            key=lambda m: ("preview" in m or "exp" in m, "flash" not in m, "lite" in m),
        )
    else:  # ollama : les modèles installés
        ranked = usable

    ordered: list[str] = []
    if wanted and wanted in available:
        ordered.append(wanted)
    for model in ranked:
        if model not in ordered:
            ordered.append(model)
    return ordered[:limit]