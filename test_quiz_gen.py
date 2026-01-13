
import sys
import os

# Add pipeline and backend to path
sys.path.append(os.path.abspath("backend"))
sys.path.append(os.path.abspath("pipeline"))

from app.services.quiz_engine import QuizEngine
import google.generativeai as genai
from app.config import get_settings


def test_generate():
    print("Test de génération de quiz...")
    
    # Mock session
    engine = QuizEngine(db=None)
    
    # Test generation
    from app.schemas.quiz import QuizGenerationRequest
    
    request = QuizGenerationRequest(
        subject="Histoire du Burkina Faso",
        difficulty="Facile",
        count=3,
        concours="Concours Directs"
    )

    questions = engine.generate_quiz(request)

    quiz = {
        "id": "quiz_test",
        "subject": request.subject,
        "questions": [
            {
                "texte": q.content,
                "options": q.options,
                "reponse": q.correct_answer,
                "explication": q.explanation,
                "source": getattr(q, 'source_document', 'generated') or 'generated'
            }
            for q in questions
        ]
    }
    
    print("\n--- Quiz Généré ---")
    print(f"ID: {quiz['id']}")
    print(f"Sujet: {quiz['subject']}")
    
    for i, q in enumerate(quiz['questions']):
        print(f"\nQ{i+1}: {q['texte']}")
        print(f"   Options: {q['options']}")
        print(f"   Réponse: {q['reponse']}")
        print(f"   Explication: {q.get('explication', 'N/A')}")
        print(f"   Source: {q['source']}")

    print("\n--- Simulation de Réponse ---")
    for i, q in enumerate(quiz['questions']):
        print(f"\n[Question {i+1}] {q['texte']}")
        for key, val in q['options'].items():
             print(f"   {key}) {val}")
        correct_key = q['reponse']
        # Trouver une clé incorrecte
        wrong_key = next((k for k in q['options'].keys() if k != correct_key), None)
        
        # Simulation Mauvaise Réponse
        if wrong_key:
            print(f" > Utilisateur choisit: {wrong_key} ({q['options'][wrong_key]})")
            print(f"   ❌ Incorrect. La bonne réponse était {correct_key}.")
            print(f"   💡 Explication: {q.get('explication', '')}")
        
        # Simulation Bonne Réponse
        print(f" > Utilisateur choisit: {correct_key} ({q['options'][correct_key]})")
        print(f"   ✅ Correct !")
        print(f"   💡 Explication: {q.get('explication', '')}")

if __name__ == "__main__":
    try:
        test_generate()
    except Exception as e:
        print(f"Erreur: {e}")
        import traceback
        traceback.print_exc()
