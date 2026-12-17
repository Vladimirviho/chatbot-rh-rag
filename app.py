"""Interface Streamlit du chatbot RH : questions, réponses et sources retrouvées.

Lancement :  streamlit run app.py
Prérequis :  avoir construit un index avec  python rag_cli.py index
"""
import re
from pathlib import Path

import streamlit as st

from src.config import PROVIDERS
from src.embeddings import embedding_settings, get_embeddings
from src.providers import has_key
from src.rag import ask, build_chain
from src.stores import load_index

st.set_page_config(page_title="Chatbot RH", page_icon="💼", layout="wide")

if "messages" not in st.session_state:
    st.session_state.messages = []


def available_indexes(backend: str, model: str) -> list[dict]:
    """Repère dans le dossier index/ les bases construites avec les embeddings actuels."""
    prefix = re.sub(r"[^a-zA-Z0-9_.-]+", "-", f"{backend}_{model}")
    pattern = re.compile(rf"^(chroma|faiss|qdrant)_{re.escape(prefix)}_(\d+)_(\d+)$")
    found = []
    for path in sorted(Path("index").glob("*")) if Path("index").exists() else []:
        match = pattern.match(path.name)
        if path.is_dir() and match:
            found.append(
                {"store": match.group(1), "chunk": int(match.group(2)), "overlap": int(match.group(3)), "path": str(path)}
            )
    return found


@st.cache_resource(show_spinner="Chargement de l'index...")
def get_index(store: str, path: str, backend: str, model: str):
    return load_index(store, get_embeddings(backend, model), path)


def render_sources(sources: list[dict]) -> None:
    with st.expander(f"Sources retrouvées ({len(sources)} extraits)"):
        for source in sources:
            st.markdown(f"**{source['chunk_id']}**")
            st.text(source["snippet"])


# ----------------------------------------------------------------------------- barre latérale
st.sidebar.title("Réglages")
backend, embed_model = embedding_settings()
st.sidebar.caption(f"Embeddings : {backend} ({embed_model})")

indexes = available_indexes(backend, embed_model)
if not indexes:
    st.title("Chatbot RH")
    st.error("Aucun index trouvé pour ces embeddings.")
    st.markdown("Construis-en un avec la commande :  \n`python rag_cli.py index --store chroma`")
    st.stop()

labels = {f"{i['store']} · chunks de {i['chunk']} (chevauchement {i['overlap']})": i for i in indexes}
chosen = labels[st.sidebar.selectbox("Index", list(labels))]
k = st.sidebar.slider("Extraits retrouvés (k)", 1, 8, 4)

providers = [name for name, p in PROVIDERS.items() if has_key(name) and p.default_model]
if not providers:
    st.title("Chatbot RH")
    st.error("Aucun fournisseur de modèle disponible : vérifie les clés et les variables *_MODEL du .env.")
    st.stop()
provider = st.sidebar.selectbox("Modèle de réponse", providers, format_func=lambda n: f"{PROVIDERS[n].label} · {PROVIDERS[n].default_model}")
if st.sidebar.button("Nouvelle conversation"):
    st.session_state.messages = []
    st.rerun()
st.sidebar.caption("Chaque question est traitée seule : le chatbot ne garde pas la conversation en mémoire.")

# ----------------------------------------------------------------------------- page
st.title("Chatbot RH")
st.caption("Entreprise fictive Zenith Démo. Les réponses viennent uniquement des 7 documents RH du projet.")

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        if message.get("refused"):
            st.info(message["content"])
        elif message.get("error"):
            st.error(message["content"])
        else:
            st.markdown(message["content"])
        if message.get("caption"):
            st.caption(message["caption"])
        if message.get("sources"):
            render_sources(message["sources"])

question = st.chat_input("Pose une question sur les congés, le télétravail, les notes de frais...")
if question:
    st.session_state.messages.append({"role": "user", "content": question})
    with st.chat_message("user"):
        st.markdown(question)
    with st.chat_message("assistant"):
        with st.spinner("Recherche dans les documents et rédaction de la réponse..."):
            index = get_index(chosen["store"], chosen["path"], backend, embed_model)
            chain = build_chain(index.retriever(k), provider, PROVIDERS[provider].default_model)
            answer = ask(chain, question)
        reply = {"role": "assistant"}
        if not answer.ok:
            reply.update(content=answer.error, error=True)
            st.error(answer.error)
        else:
            caption = f"{PROVIDERS[provider].label} · {PROVIDERS[provider].default_model} · {answer.latency:.1f} s"
            reply.update(content=answer.text, refused=answer.refused, caption=caption, sources=answer.sources)
            if answer.refused:
                st.info(answer.text)
            else:
                st.markdown(answer.text)
            st.caption(caption)
            render_sources(answer.sources)
    st.session_state.messages.append(reply)