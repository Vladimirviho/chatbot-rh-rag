# LlamaIndex et LangChain : comparaison de la recherche (ollama, bge-m3, k=4)

Part des questions pour lesquelles tous les documents attendus figurent parmi les chunks retrouvés.

| Bibliothèque | Découpage | Chunks | Bonnes sources | Questions ratées |
|---|---|---|---|---|
| LlamaIndex | 80 mots (chevauchement 10) | 22 | 17/17 (100%) | - |
| LangChain + ChromaDB | 500 caractères (chevauchement 50) | 21 | 17/17 (100%) | - |
