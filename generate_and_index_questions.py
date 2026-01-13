"""
Script simplifie de generation et indexation (sans emojis pour Windows).
"""

import sys
import os
import time

# Ajout du chemin pour les imports
sys.path.append(os.path.abspath("backend"))
sys.path.append(os.path.abspath("pipeline"))

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Import direct du modèle
sys.path.insert(0, os.path.abspath("backend"))
from app.models.quiz import Question
from app.config import get_settings
from app.schemas.quiz import QuizGenerationRequest
from app.services.quiz_engine import QuizGeneratorService

from pipeline.indexer.vector_store import vector_store
from pipeline.indexer.embeddings import embedder_service


# Configuration
SUBJECTS_CONFIG = [
    {"subject": "Histoire du Burkina Faso", "difficulty": "Facile", "count": 5},
    {"subject": "Histoire du Burkina Faso", "difficulty": "Moyen", "count": 5},
    {"subject": "Geographie du Burkina Faso", "difficulty": "Facile", "count": 5},
    {"subject": "Culture et Traditions Burkinabe", "difficulty": "Facile", "count": 5},
    {"subject": "Institutions Politiques du Burkina Faso", "difficulty": "Moyen", "count": 5},
    {"subject": "Economie du Burkina Faso", "difficulty": "Moyen", "count": 5},
]


def setup_database():
    settings = get_settings()
    # Force localhost if running locally outside docker but config points to 'db'
    db_url = settings.database_url
    if "@db:" in db_url:
        print("[INFO] Remplacement de 'db' par 'localhost' pour l'exécution locale.")
        db_url = db_url.replace("@db:", "@localhost:")
        
    engine = create_engine(db_url)
    Session = sessionmaker(bind=engine)
    return Session()


def generate_questions(db):
    print("[AI] Generation de questions via Gemini...")
    
    service = QuizGeneratorService(db=db)
    all_questions = []
    
    for i, config in enumerate(SUBJECTS_CONFIG, 1):
        print(f"\n[{i}/{len(SUBJECTS_CONFIG)}] {config['subject']} ({config['difficulty']})")
        
        request = QuizGenerationRequest(
            subject=config["subject"],
            difficulty=config["difficulty"],
            count=config["count"],
            concours="Concours Directs"
        )
        
        try:
            questions = service.generate_quiz(request)
            all_questions.extend(questions)
            print(f"   [OK] {len(questions)} questions generees")
            
            if i < len(SUBJECTS_CONFIG):
                print("   [WAIT] Pause de 5 secondes...")
                time.sleep(5)
                
        except Exception as e:
            print(f"   [ERROR] {e}")
            continue
    
    print(f"\n[OK] Total: {len(all_questions)} questions")
    return all_questions


def index_to_milvus(db):
    print("\n[DB] Indexation dans Milvus...")
    
    questions = db.query(Question).filter(
        Question.content.isnot(None),
        Question.options.isnot(None),
        Question.correct_answer.isnot(None)
    ).all()
    
    if len(questions) == 0:
        print("[WARN] Aucune question a indexer")
        return
    
    print(f"[INFO] {len(questions)} questions a indexer")
    
    texts = []
    embeddings = []
    subjects = []
    difficulties = []
    metadatas = []
    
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
        
        if i % 5 == 0:
            print(f"  Progression: {i}/{len(questions)}")
    
    print("[DB] Insertion dans Milvus...")
    vector_store.insert(
        texts=texts,
        embeddings=embeddings,
        subjects=subjects,
        difficulties=difficulties,
        metadatas=metadatas
    )
    
    print(f"[OK] {len(questions)} questions indexees!")
    print(f"[INFO] Total entites Milvus: {vector_store.count()}")


def test_rag_search():
    print("\n[TEST] Recherche RAG...")
    
    test_queries = [
        "Histoire du Burkina Faso",
        "Geographie et climat",
        "Culture et traditions"
    ]
    
    for query in test_queries:
        print(f"\n[QUERY] '{query}'")
        
        query_emb = embedder_service.embed(query)
        results = vector_store.search(
            query_embedding=query_emb.tolist(),
            top_k=3,
            score_threshold=0.5
        )
        
        print(f"   [RESULT] {len(results)} resultats")
        for i, hit in enumerate(results, 1):
            print(f"      [{i}] Score: {hit['similarity']} | {hit['subject']}")


def main():
    print("=" * 70)
    print("GENERATION ET INDEXATION AUTOMATIQUE")
    print("=" * 70)
    
    if not vector_store.connected:
        print("[ERROR] Milvus non connecte. Lancez 'docker-compose up -d milvus'")
        sys.exit(1)
    
    print("\n[DB] Configuration...")
    db = setup_database()
    
    try:
        existing_count = db.query(Question).count()
        print(f"[INFO] Questions existantes: {existing_count}")
        
        if existing_count > 0:
            response = input("\n[?] Generer plus de questions? (o/n): ")
            if response.lower() != 'o':
                print("[INFO] Indexation uniquement...")
                index_to_milvus(db)
                test_rag_search()
                return
        
        print("\n" + "=" * 70)
        print("ETAPE 1/3: GENERATION")
        print("=" * 70)
        generate_questions(db)
        
        print("\n" + "=" * 70)
        print("ETAPE 2/3: INDEXATION")
        print("=" * 70)
        index_to_milvus(db)
        
        print("\n" + "=" * 70)
        print("ETAPE 3/3: TEST RAG")
        print("=" * 70)
        test_rag_search()
        
        print("\n" + "=" * 70)
        print("[OK] PROCESSUS TERMINE")
        print("=" * 70)
        print("\n[INFO] Lancez 'python test_quiz_gen.py' pour tester le RAG!")
        
    except KeyboardInterrupt:
        print("\n\n[WARN] Interrompu")
    except Exception as e:
        print(f"\n[ERROR] {e}")
        import traceback
        traceback.print_exc()
    finally:
        db.close()


if __name__ == "__main__":
    main()
