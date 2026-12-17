"""Chargement des documents et découpage en chunks."""
from pathlib import Path

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

# On coupe d'abord aux titres, puis aux paragraphes, puis aux phrases, puis aux mots.
SEPARATORS = ["\n## ", "\n# ", "\n\n", "\n", ". ", " ", ""]


def load_documents(docs_dir: str = "data/docs") -> list[Document]:
    """Lit tous les fichiers .md du dossier. Le titre (première ligne) et le nom du fichier sont gardés."""
    documents = []
    for path in sorted(Path(docs_dir).glob("*.md")):
        text = path.read_text(encoding="utf-8")
        title = text.splitlines()[0].lstrip("# ").strip() if text.strip() else path.stem
        documents.append(Document(page_content=text, metadata={"source": path.name, "title": title}))
    if not documents:
        raise FileNotFoundError(f"Aucun fichier .md trouvé dans {docs_dir}")
    return documents


def split_documents(
    documents: list[Document],
    chunk_size: int = 500,
    chunk_overlap: int = 50,
    with_title: bool = True,
) -> list[Document]:
    """Découpe les documents en chunks de `chunk_size` caractères, avec un chevauchement.

    with_title=True : le titre du document est ajouté au début de chaque chunk, pour que
    le passage garde son contexte (« Charte du télétravail ... »).
    """
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size, chunk_overlap=chunk_overlap, separators=SEPARATORS
    )
    chunks = splitter.split_documents(documents)
    counters: dict[str, int] = {}
    for chunk in chunks:
        source = chunk.metadata["source"]
        counters[source] = counters.get(source, 0) + 1
        chunk.metadata["chunk_id"] = f"{source}#{counters[source]}"
        if with_title:
            chunk.page_content = f"{chunk.metadata['title']}\n{chunk.page_content}"
    return chunks