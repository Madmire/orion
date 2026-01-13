"""
Script simple pour indexer les questions existantes dans Milvus.
"""

import sys
import os

sys.path.append(os.path.abspath("backend"))
sys.path.append(os.path.abspath("pipeline"))

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

sys.path.insert(0, os.path.abspath("backend"))
from app.models.quiz import Question
from app.config import get_settings
from pipeline.indexer.vector_store import vector_store
from pipeline.indexer.embeddings import embedder_service

print("=" * 70)
print("INDEXATION DES QUESTIONS DANS MILVUS")
print("=" * 70)

if not vector_store.connected:
    print("[ERROR] Milvus non connecte!")
    sys.exit(1)

settings = get_settings()
db_url = settings.database_url
if "@db:" in db_url:
    print("[INFO] Remplacement de 'db' par 'localhost' pour l'exécution locale.")
    db_url = db_url.replace("@db:", "@localhost:")

engine = create_engine(db_url)
Session = sessionmaker(bind=engine)
db = Session()

try:
    questions = db.query(Question).filter(
        Question.content.isnot(None),
        Question.options.isnot(None),
        Question.correct_answer.isnot(None)
    ).all()
    
    print(f"[INFO] {len(questions)} questions trouvees en base")
    
    if len(questions) == 0:
        print("[WARN] Aucune question a indexer")
        sys.exit(0)
    
    texts, embeddings, subjects, difficulties, metadatas = [], [], [], [], []
    
    print("[COMPUTE] Generation des embeddings...")
    for i, q in enumerate(questions, 1):
        search_text = f"Matiere: {q.subject or 'General'} | Question: {q.content}"
        emb = embedder_service.embed(search_text)
        
        texts.append(search_text)
        embeddings.append(emb.tolist())
        subjects.append(q.subject or "General")
        difficulties.append(q.difficulty or "moyen")
        metadatas.append({
            "options": q.options,
            "reponse": q.correct_answer,
            "explication": q.explanation or "",
            "type_concours": q.concours or "general",
            "question_id": q.id
        })
        
        print(f"  [{i}/{len(questions)}] {q.subject}")
    
    print("\n[DB] Insertion dans Milvus...")
    vector_store.insert(texts, embeddings, subjects, difficulties, metadatas)
    
    print(f"[OK] {len(questions)} questions indexees dans Milvus!")
    print(f"[INFO] Total entites Milvus: {vector_store.count()}")
    
    # Test de recherche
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
        print(f"      {hit['content'][:80]}...")
    
    print("\n" + "=" * 70)
    print("[OK] INDEXATION TERMINEE AVEC SUCCES")
    print("=" * 70)
    print("\n[INFO] Relancez 'python test_quiz_gen.py' pour voir le RAG en action!")
    print("[INFO] Les questions devraient maintenant avoir 'Source: RAG_DATABASE'")
    
except Exception as e:
    print(f"[ERROR] {e}")
    import traceback
    traceback.print_exc()
finally:
    db.close()
