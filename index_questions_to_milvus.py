"""
Script d'indexation des questions dans Milvus pour le RAG.

Usage:
    python index_questions_to_milvus.py

Ce script :
1. Se connecte à PostgreSQL
2. Récupère toutes les questions valides
3. Génère leurs embeddings
4. Les insère dans Milvus
"""

import sys
import os

# Ajout du chemin pour les imports
sys.path.append(os.path.abspath("backend"))
sys.path.append(os.path.abspath("pipeline"))

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from backend.app.models.quiz import Question
from backend.app.config import get_settings
from pipeline.indexer.vector_store import vector_store
from pipeline.indexer.embeddings import embedder_service

def index_all_questions():
    """Indexe toutes les questions de PostgreSQL dans Milvus."""
    
    settings = get_settings()
    
    # Connexion à PostgreSQL
    print("📊 Connexion à PostgreSQL...")
    engine = create_engine(settings.database_url)
    Session = sessionmaker(bind=engine)
    db = Session()
    
    try:
        # Récupération des questions
        print("🔍 Récupération des questions...")
        questions = db.query(Question).filter(
            Question.content.isnot(None),
            Question.options.isnot(None),
            Question.correct_answer.isnot(None)
        ).all()
        
        print(f"✅ {len(questions)} questions trouvées")
        
        if len(questions) == 0:
            print("⚠️  Aucune question à indexer. Ajoutez d'abord des questions en base.")
            return
        
        # Préparation des données pour Milvus
        texts = []
        embeddings = []
        subjects = []
        difficulties = []
        metadatas = []
        
        print("🧮 Génération des embeddings...")
        for i, q in enumerate(questions, 1):
            # Construction du texte pour l'embedding (sémantique)
            search_text = f"Matière: {q.subject or 'Général'} | Question: {q.content}"
            
            # Génération de l'embedding
            emb = embedder_service.embed(search_text)
            
            texts.append(search_text)
            embeddings.append(emb.tolist())
            subjects.append(q.subject or "Général")
            difficulties.append(q.difficulty or "moyen")
            
            # Métadonnées JSON
            metadatas.append({
                "options": q.options,
                "reponse": q.correct_answer,
                "explication": q.explanation or "",
                "type_concours": q.concours or "general",
                "question_id": q.id
            })
            
            if i % 10 == 0:
                print(f"  Progression: {i}/{len(questions)}")
        
        # Insertion dans Milvus
        print("💾 Insertion dans Milvus...")
        vector_store.insert(
            texts=texts,
            embeddings=embeddings,
            subjects=subjects,
            difficulties=difficulties,
            metadatas=metadatas
        )
        
        print(f"✅ {len(questions)} questions indexées avec succès dans Milvus!")
        print(f"📊 Total d'entités dans Milvus: {vector_store.count()}")
        
    except Exception as e:
        print(f"❌ Erreur lors de l'indexation: {e}")
        import traceback
        traceback.print_exc()
    finally:
        db.close()


def test_search():
    """Test de recherche après indexation."""
    print("\n🔍 Test de recherche RAG...")
    
    query = "Question sur l'histoire du Burkina Faso"
    print(f"Requête: '{query}'")
    
    # Génération de l'embedding de la requête
    query_emb = embedder_service.embed(query)
    
    # Recherche
    results = vector_store.search(
        query_embedding=query_emb.tolist(),
        top_k=3,
        score_threshold=0.5
    )
    
    print(f"\n📋 {len(results)} résultats trouvés:")
    for i, hit in enumerate(results, 1):
        print(f"\n  [{i}] Similarité: {hit['similarity']}")
        print(f"      Sujet: {hit['subject']}")
        print(f"      Contenu: {hit['content'][:100]}...")
        print(f"      Métadonnées: {hit['metadata']}")


if __name__ == "__main__":
    print("=" * 60)
    print("🚀 INDEXATION DES QUESTIONS DANS MILVUS")
    print("=" * 60)
    
    # Vérification de la connexion Milvus
    if not vector_store.connected:
        print("❌ Milvus n'est pas connecté. Lancez 'docker-compose up -d milvus'")
        sys.exit(1)
    
    # Indexation
    index_all_questions()
    
    # Test
    test_search()
    
    print("\n" + "=" * 60)
    print("✅ INDEXATION TERMINÉE")
    print("=" * 60)
