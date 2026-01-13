"""
Script ultra-simple pour indexer dans Milvus (sans SQLAlchemy ORM).
"""

import sys
import os

sys.path.append(os.path.abspath("pipeline"))

from pipeline.indexer.vector_store import vector_store
from pipeline.indexer.embeddings import embedder_service

print("=" * 70)
print("INDEXATION MANUELLE DANS MILVUS")
print("=" * 70)

if not vector_store.connected:
    print("[ERROR] Milvus non connecte!")
    sys.exit(1)

# Questions de test (vous pouvez en ajouter plus)
test_questions = [
    {
        "subject": "Histoire du Burkina Faso",
        "difficulty": "Facile",
        "content": "En quelle annee le Burkina Faso a-t-il obtenu son independance?",
        "options": {"A": "1958", "B": "1960", "C": "1963", "D": "1970"},
        "correct_answer": "B",
        "explanation": "Le Burkina Faso (alors Haute-Volta) a obtenu son independance le 5 aout 1960.",
        "concours": "Concours Directs"
    },
    {
        "subject": "Histoire du Burkina Faso",
        "difficulty": "Moyen",
        "content": "Qui etait Thomas Sankara?",
        "options": {
            "A": "Un ecrivain",
            "B": "Un president revolutionnaire",
            "C": "Un musicien",
            "D": "Un athlete"
        },
        "correct_answer": "B",
        "explanation": "Thomas Sankara fut president du Burkina Faso de 1983 a 1987 et a mene une revolution socialiste.",
        "concours": "Concours Directs"
    },
    {
        "subject": "Geographie du Burkina Faso",
        "difficulty": "Facile",
        "content": "Quelle est la capitale du Burkina Faso?",
        "options": {"A": "Bobo-Dioulasso", "B": "Ouagadougou", "C": "Koudougou", "D": "Banfora"},
        "correct_answer": "B",
        "explanation": "Ouagadougou est la capitale et la plus grande ville du Burkina Faso.",
        "concours": "Concours Directs"
    },
    {
        "subject": "Culture Burkinabe",
        "difficulty": "Moyen",
        "content": "Quel est le festival de cinema le plus celebre du Burkina Faso?",
        "options": {"A": "FESPACO", "B": "Cannes", "C": "FESTIMA", "D": "SNC"},
        "correct_answer": "A",
        "explanation": "Le FESPACO (Festival Panafricain du Cinema de Ouagadougou) est le plus grand festival de cinema africain.",
        "concours": "Concours Directs"
    },
    {
        "subject": "Economie du Burkina Faso",
        "difficulty": "Moyen",
        "content": "Quelle est la principale culture d'exportation du Burkina Faso?",
        "options": {"A": "Le cafe", "B": "Le cacao", "C": "Le coton", "D": "Le riz"},
        "correct_answer": "C",
        "explanation": "Le coton est la principale culture d'exportation du Burkina Faso, surnomme 'l'or blanc'.",
        "concours": "Concours Directs"
    }
]

print(f"[INFO] {len(test_questions)} questions a indexer")

texts, embeddings, subjects, difficulties, metadatas = [], [], [], [], []

print("[COMPUTE] Generation des embeddings...")
for i, q in enumerate(test_questions, 1):
    search_text = f"Matiere: {q['subject']} | Question: {q['content']}"
    emb = embedder_service.embed(search_text)
    
    texts.append(search_text)
    embeddings.append(emb.tolist())
    subjects.append(q['subject'])
    difficulties.append(q['difficulty'])
    metadatas.append({
        "options": q['options'],
        "reponse": q['correct_answer'],
        "explication": q['explanation'],
        "type_concours": q['concours']
    })
    
    print(f"  [{i}/{len(test_questions)}] {q['subject']}")

print("\n[DB] Insertion dans Milvus...")
vector_store.insert(texts, embeddings, subjects, difficulties, metadatas)

print(f"[OK] {len(test_questions)} questions indexees!")
print(f"[INFO] Total entites Milvus: {vector_store.count()}")

# Test
print("\n[TEST] Recherche RAG...")
query = "Histoire du Burkina Faso"
query_emb = embedder_service.embed(query)
results = vector_store.search(
    query_embedding=query_emb.tolist(),
    top_k=3,
    score_threshold=0.5
)

print(f"[RESULT] {len(results)} resultats pour '{query}':")
for i, hit in enumerate(results, 1):
    print(f"  [{i}] Score: {hit['similarity']:.3f} | {hit['subject']}")

print("\n" + "=" * 70)
print("[OK] INDEXATION TERMINEE")
print("=" * 70)
print("\n[INFO] Lancez 'python test_quiz_gen.py' pour tester le RAG!")
