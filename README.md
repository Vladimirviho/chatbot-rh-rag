\# chatbot-rh-rag



Chatbot RH fondé sur le \*\*RAG\*\* (\*Retrieval-Augmented Generation\*) : il répond aux questions des employés

\*\*uniquement à partir des documents de l'entreprise\*\*, cite ses sources et refuse de répondre quand l'information

n'y figure pas. Le projet compare tailles de chunks, bases vectorielles (ChromaDB, FAISS, Qdrant) et

bibliothèques (LangChain, LlamaIndex), et mesure les hallucinations sur un jeu de questions.



Les documents sont \*\*fictifs\*\* (entreprise « Zenith Démo ») : aucune donnée réelle n'est utilisée.



\## Principe



1\. \*\*Indexation\*\* : les 7 documents sont découpés en chunks, transformés en embeddings (vecteurs de nombres)

&#x20;  par le modèle multilingue `bge-m3` tournant en local dans Ollama, puis rangés dans une base vectorielle.

2\. \*\*Question\*\* : la question est transformée en embedding, les k chunks les plus proches sont retrouvés,

&#x20;  puis un modèle de langage rédige la réponse à partir de ces seuls extraits.

3\. \*\*Refus\*\* : si les extraits ne contiennent pas la réponse, le modèle doit répondre qu'il ne sait pas.



\## Le corpus et l'évaluation



\- 7 documents RH en français (congés, télétravail, notes de frais, intégration, charte informatique, avantages

&#x20; et formation, évaluation et carrière), avec des règles mises à jour et des chiffres précis.

\- 21 questions dans `eval/questions.json` : 17 avec réponse (dont une règle modifiée entre deux versions,

&#x20; une question à croiser sur deux documents et des questions à plusieurs règles) et 4 \*\*hors corpus\*\*

&#x20; (le chatbot doit refuser).

\- Mesures : bonnes réponses (présence des éléments attendus), refus corrects, bonnes sources retrouvées,

&#x20; latence, erreurs d'appel.



\## Résultats



Machine sans GPU, embeddings `bge-m3` (1024 dimensions) via Ollama, décembre 2026.



\### Recherche seule (sans modèle de réponse)



Part des 17 questions pour lesquelles tous les documents attendus figurent parmi les k chunks retrouvés.



| Taille des chunks | Chunks | k=1 | k=3 | k=5 |

|---|---|---|---|---|

| 200 caractères | 54 | 16/17 | 16/17 | 16/17 |

| 500 caractères | 21 | 15/17 | 16/17 | 17/17 |

| 1000 caractères | 12 | 16/17 | 17/17 | 17/17 |



\- ChromaDB, FAISS et Qdrant donnent \*\*exactement les mêmes scores\*\* : avec 21 chunks et les mêmes embeddings,

&#x20; la recherche est exacte pour les trois. Ce test ne les départage pas.

\- Avec des chunks de 200 caractères, la question qui demande deux documents (télétravail et intégration)

&#x20; échoue même avec k=5 : les extraits retrouvés viennent du même document.

\- Des chunks plus grands retrouvent plus facilement les bons documents, mais envoient plus de texte

&#x20; au modèle (plus de tokens sur un quota gratuit).

\- LlamaIndex (chunks de 80 mots) et LangChain avec ChromaDB (chunks de 500 caractères) retrouvent tous deux

&#x20; les bons documents pour 17 questions sur 17 avec k=4.



\### Chatbot complet (chunks de 500, k=4, ChromaDB)



| Modèle de réponse | Bonnes réponses | Refus corrects | Bonnes sources | Latence moyenne | Erreurs d'appel |

|---|---|---|---|---|---|

| Groq `openai/gpt-oss-20b` | 17/17 | 4/4 | 100 % | 2,9 s | 0 |

| Google `gemini-flash-latest` | 11/17 | 3/4 | 100 % | 19,4 s | 7 sur 21 |



\- Les 7 erreurs de Gemini sont des erreurs serveur 503 (3) et des délais dépassés de plus de 120 s (4).

&#x20; Toutes les réponses reçues sont justes : l'écart vient de la disponibilité du service gratuit, pas de la qualité.

\- Un test manuel avec le petit modèle gratuit d'OpenRouter `liquid/lfm-3-1.7b:free` a renvoyé une réponse vide.

&#x20; Le programme la signale maintenant comme une erreur.



\### Historique et corrections



\- Un premier essai avec Groq donnait 15/17 bonnes réponses, 3/4 refus et 2 erreurs d'appel (probablement des quotas ;

&#x20; la cause exacte n'a pas été relevée). Corrections apportées : consigne interdisant de citer un document dans un refus,

&#x20; nouvelle tentative automatique après une erreur de quota ou de serveur, et conservation des sources même si le modèle échoue.

\- La question 2 (report des congés) était notée fausse alors que la réponse était juste : le test exigeait aussi la date

&#x20; du 31 mars, que la question ne demandait pas. Le test a été assoupli (il exige « 5 jours », donc l'ancienne règle

&#x20; de 3 jours reste refusée). Le score de 100 % tient compte de cette correction.



\## Limites



\- \*\*Petit jeu de test\*\* : 7 documents et 21 questions. Une question vaut environ 6 points ; les écarts d'une question

&#x20; ne sont pas significatifs. Un seul essai par configuration.

\- \*\*Questions proches du vocabulaire des documents\*\* : les scores sont probablement plus élevés que sur des questions

&#x20; d'employés réelles.

\- \*\*Notation automatique par mots-clés\*\* : elle peut accepter une réponse partielle ou refuser une bonne réponse

&#x20; reformulée. La qualité de rédaction n'est pas évaluée.

\- \*\*Les trois bases vectorielles ne sont pas départagées\*\* : le corpus est trop petit pour que leurs différences

&#x20; (recherche approchée, filtres, passage à l'échelle) apparaissent.

\- \*\*Comparaisons de bibliothèques indicatives\*\* : LlamaIndex mesure ses chunks en mots, LangChain en caractères.

\- \*\*Pas de mémoire de conversation\*\* : chaque question est traitée seule.

\- Les offres gratuites ont des quotas et des pannes ; les latences et les erreurs dépendent du moment.

\- Pas d'évaluation automatique avancée (RAGAS) ni de suivi en production.



\## Installation (Windows, PowerShell)



```powershell

git clone https://github.com/Vladimirviho/chatbot-rh-rag.git

cd chatbot-rh-rag

python -m venv .venv

.venv\\Scripts\\Activate.ps1

pip install -r requirements.txt

Copy-Item .env.example .env

notepad .env

ollama pull bge-m3

```



Dans `.env`, renseigne au moins une clé (Groq : console.groq.com/keys) et le modèle correspondant

(`GROQ\_MODEL`). Ollama doit être lancé.



\## Utilisation



```powershell

python rag\_cli.py check                                   # vérifie les embeddings

python rag\_cli.py index --store chroma                    # construit l'index (aussi : faiss, qdrant)

python rag\_cli.py ask "Combien de jours de télétravail par semaine ?" --show-chunks

python rag\_cli.py eval --retrieval-only                   # évalue la recherche, sans quota

python rag\_cli.py eval --provider groq --pause 4          # évalue le chatbot complet

python rag\_cli.py compare                                 # tailles de chunks et bases

python llamaindex\_demo.py                                 # même recherche avec LlamaIndex

streamlit run app.py                                      # interface web

```



Les rapports sont écrits dans `results/`.



\## Structure



```

chatbot-rh-rag/

├── app.py                 # interface Streamlit

├── rag\_cli.py             # check, index, ask, eval, compare

├── llamaindex\_demo.py     # comparaison LangChain / LlamaIndex

├── check\_corpus.py        # vérifie le corpus et les questions

├── data/docs/             # 7 documents RH fictifs

├── eval/questions.json    # 21 questions d'évaluation

├── results/               # rapports d'évaluation et de comparaison

└── src/

&#x20;   ├── embeddings.py      # Ollama (bge-m3), cache, mode de test

&#x20;   ├── loaders.py         # lecture et découpage

&#x20;   ├── stores.py          # ChromaDB, FAISS, Qdrant

&#x20;   ├── rag.py             # chaîne LangChain, refus, nouvelles tentatives

&#x20;   ├── evaluate.py        # métriques

&#x20;   ├── config.py, providers.py, models.py   # accès aux modèles de langage (repris du projet S17)

```



\## Sécurité



\- Les clés sont dans `.env`, exclu de Git. `.env.example` ne contient aucune clé.

\- Les documents sont fictifs : n'indexe pas de documents confidentiels avec une offre gratuite

&#x20; qui peut exploiter les messages.

