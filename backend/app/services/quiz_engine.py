from typing import List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import func
from pydantic import BaseModel, Field

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import PromptTemplate
from langchain_core.output_parsers import PydanticOutputParser

from ..models.quiz import Question
from ..schemas.quiz import QuizGenerationRequest, QuestionCreate
from ..config import get_settings

import sys
import os

# Imports des services du pipeline
try:
    from pipeline.indexer.vector_store import vector_store
    from pipeline.indexer.embeddings import embedder_service
except ImportError:
    # Fallback pour le développement
    current_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.abspath(os.path.join(current_dir, "../../../.."))
    if project_root not in sys.path:
        sys.path.append(project_root)
    
    try:
        from pipeline.indexer.vector_store import vector_store
        from pipeline.indexer.embeddings import embedder_service
    except ImportError:
        print("Warning: Impossible d'importer pipeline.indexer. Le RAG ne fonctionnera pas.")
        vector_store = None
        embedder_service = None


class QuizOutputContainer(BaseModel):
    """Container pour la sortie structurée du LLM."""
    questions: List[QuestionCreate]


class QuizGeneratorService:
    """service responsable de la creation et generation de quiz."""
    
    def __init__(self, db: Session):
        self.db = db
        self.settings = get_settings()
        
        # configuration du llm (gemini)
        # on utilise le modele gemini-pro par defaut
        if self.settings.gemini_api_key or self.settings.google_api_key:
            api_key = self.settings.gemini_api_key or self.settings.google_api_key
            self.llm = ChatGoogleGenerativeAI(
                model="gemini-flash-latest",
                google_api_key=api_key,
                temperature=0.4,
                max_retries=5
            )
        else:
            self.llm = None
            print("warning: gemini_api_key is missing")

    def generate_quiz(self, request: QuizGenerationRequest) -> List[Question]:
        """
        construit un quiz en combinant recherche locale, RAG et generation ia.
        """
        questions = []
        
        # 1. recherche RAG (Vector Store)
        rag_questions = self._search_vector_store(request)
        questions.extend(rag_questions)
        
        # 2. recherche locale (SQL) si besoin
        if len(questions) < request.count:
            local_questions = self._search_local(request)
            # Dédoublonnage simple basé sur le contenu
            existing_contents = {q.content for q in questions}
            for q in local_questions:
                if q.content not in existing_contents:
                    questions.append(q)
                    existing_contents.add(q.content)
        
        # filtrer les questions incompletes (validation basique)
        valid_questions = []
        for q in questions:
            if q.content and q.correct_answer and q.options:
                valid_questions.append(q)
        
        questions = valid_questions
        
        # 3. si pas assez de questions, generation ia
        if len(questions) < request.count:
            remaining = request.count - len(questions)
            
            # on ne lance l'ia que si on a configure la cle
            if self.llm and remaining > 0:
                try:
                    new_questions = self._generate_with_llm(request, count=remaining)
                    
                    # convertir les objets pydantic en objets orm
                    for nq in new_questions:
                        q_orm = Question(
                            content=nq.content,
                            question_type=nq.question_type,
                            options=nq.options,
                            correct_answer=nq.correct_answer,
                            explanation=nq.explanation,
                            subject=request.subject, 
                            difficulty=request.difficulty,
                            concours=request.concours
                        )
                        questions.append(q_orm)
                        
                        # Sauvegarder en base pour enrichir le cache local
                        if self.db:
                            try:
                                self.db.add(q_orm)
                                self.db.commit()
                                self.db.refresh(q_orm)
                            except Exception as e:
                                self.db.rollback()
                                print(f"Erreur sauvegarde question: {e}")
                except Exception as e:
                    print(f"erreur generation llm: {e}")
                    import traceback
                    traceback.print_exc()
            
        return questions[:request.count]

    def _generate_with_llm(self, request: QuizGenerationRequest, count: int) -> List[QuestionCreate]:
        """
        genere des questions via gemini en utilisant langchain.
        """
        import time
        from google.api_core.exceptions import ResourceExhausted

        parser = PydanticOutputParser(pydantic_object=QuizOutputContainer)
        
        prompt_template = PromptTemplate(
            template="""
            Tu es un expert enseignant du Burkina Faso chargé de créer des questions de quiz pour des étudiants préparant des concours nationaux (Fonction Publique, ENAREF, Police, etc.).
            
            Sujet: {subject}
            Niveau: {difficulty}
            Concours cible: {concours}
            Nombre de questions à générer: {count}
            
            Consignes :
            1. Adapte le contenu au contexte du Burkina Faso (géographie, histoire, institutions, culture) si le sujet le permet.
            2. Génère exactement {count} questions de type QCM.
            3. Chaque question doit avoir 4 options, dont une seule correcte.
            4. Fournis une explication pédagogique.
            
            {format_instructions}
            
            Assure-toi que le format JSON est parfaitement valide.
            """,
            input_variables=["subject", "difficulty", "concours", "count"],
            partial_variables={"format_instructions": parser.get_format_instructions()}
        )
        
        # construction de la chaine
        chain = prompt_template | self.llm | parser
        
        max_retries = 3
        for attempt in range(max_retries):
            try:
                output = chain.invoke({
                    "subject": request.subject,
                    "difficulty": request.difficulty or "moyen",
                    "concours": request.concours or "general",
                    "count": count
                })
                return output.questions
            except Exception as e:
                # Check for rate limit error (string match or type)
                error_str = str(e)
                if "RESOURCE_EXHAUSTED" in error_str or "429" in error_str:
                    wait_time = (attempt + 1) * 10
                    print(f"Quota dépassé. Nouvelle tentative dans {wait_time}s... (Tentative {attempt+1}/{max_retries})")
                    time.sleep(wait_time)
                else:
                    print(f"echec generation langchain: {e}")
                    return []
        
        print("Abandon après plusieurs tentatives (Quota).")
        return []
    
    def _search_vector_store(self, request: QuizGenerationRequest) -> List[Question]:
        """Cherche des questions via le Vector Store (RAG)."""
        if not vector_store or not embedder_service:
            return []
            
        print(f"Recherche RAG pour : {request.subject}")
        questions = []
        try:
            # Construction de la requête sémantique
            search_query = f"Question de {request.subject} pour concours {request.concours} niveau {request.difficulty}"
            query_embedding = embedder_service.embed(search_query)
            
            # Recherche dans Milvus
            # On cherche un peu plus que demandé pour pouvoir filtrer
            results = vector_store.search(
                query_embedding=query_embedding.tolist(), 
                top_k=request.count * 2,
                score_threshold=0.60  # Seuil de pertinence
            )
            
            # Parsing des résultats RAG
            for hit in results:
                meta = hit.get('metadata', {})
                if meta:
                    # Tentative d'extraction propre du texte de la question
                    content = hit.get('content', '')
                    question_text = content
                    if '| Question:' in content:
                        question_text = content.split('| Question:')[-1].strip()
                        
                    # Création de l'objet ORM (non persisté)
                    q_orm = Question(
                        content=question_text,
                        question_type="qcm",
                        options=meta.get('options', {}),
                        correct_answer=meta.get('reponse', ''),
                        explanation=meta.get('explication', ''),
                        subject=request.subject,
                        difficulty=request.difficulty,
                        concours=request.concours,
                        source_document="RAG_DATABASE"
                    )
                    questions.append(q_orm)
        except Exception as e:
            print(f"Erreur lors du RAG : {e}")
            
        return questions

    def _search_local(self, request: QuizGenerationRequest) -> List[Question]:
        """cherche des questions existantes dans la base de donnees."""
        if not self.db:
            return []
            
        try:
            query = self.db.query(Question)
            
            # filtre par matiere
            if request.subject:
                # recherche textuelle simple ou exacte
                query = query.filter(Question.subject.ilike(f"%{request.subject}%"))
                
            # filtre par difficulte
            if request.difficulty:
                query = query.filter(Question.difficulty == request.difficulty)
                
            # filtre par concours
            if request.concours:
                query = query.filter(Question.concours == request.concours)
                
            # melange aleatoire
            query = query.order_by(func.random())
            
            return query.limit(request.count).all()
        except Exception as e:
            print(f"Erreur recherche locale: {e}")
            return []
    
    async def validate_question(self, question: QuestionCreate) -> bool:
        """
        valide la qualite d'une question avec un agent llm.
        verifie: exactitude, clarte, options plausibles.
        """
        if not self.llm:
            return True # on part du principe que c'est bon si pas d'IA
            
        prompt = f"""
        Analyse cette question de QCM destinée à un concours au Burkina Faso :
        
        Question : {question.content}
        Options : {question.options}
        Bonne réponse : {question.correct_answer}
        
        Ta tâche : Répondre UNIQUEMENT par 'OUI' si la question est valide, correcte et pertinente.
        Répondre 'NON' si elle contient une erreur factuelle ou si elle est hors sujet.
        """
        
        try:
            response = await self.llm.ainvoke(prompt)
            content = response.content
            if isinstance(content, list):
                content = " ".join([str(c) for c in content])
            content = str(content).strip().upper()
            return "OUI" in content
        except Exception as e:
            print(f"Erreur validation: {e}")
            return True # Fallback favorable

    async def generate_explanation(self, question_content: str, correct_answer: str, user_answer: str) -> str:
        """
        Génère une explication pédagogique détaillée via IA.
        Explique pourquoi la réponse de l'utilisateur est juste ou fausse.
        """
        if not self.llm:
            return "Correction automatique (IA non disponible)."
            
        is_correct = user_answer.strip().lower() == correct_answer.strip().lower()
        status = "CORRECTE" if is_correct else "INCORRECTE"
        
        prompt = f"""
        Tu es un professeur bienveillant. L'étudiant a répondu à une question de quiz.
        
        Question : "{question_content}"
        Réponse attendue : "{correct_answer}"
        Réponse de l'étudiant : "{user_answer}" ({status})
        
        Tâche : 
        1. Confirme si la réponse est bonne ou mauvaise.
        2. Explique clairement pourquoi la bonne réponse est la bonne.
        3. Si l'étudiant s'est trompé, explique pourquoi son choix était incorrect (si possible).
        4. Sois concis mais instructif (max 3 phrases).
        """
        
        try:
            response = await self.llm.ainvoke(prompt)
            content = response.content
            if isinstance(content, list):
                content = " ".join([str(c) for c in content])
            return str(content).strip()
        except Exception as e:
            print(f"Erreur explication IA: {e}")
            return f"La bonne réponse était : {correct_answer}."

# Alias for compatibility if needed, though better to update caller
QuizEngine = QuizGeneratorService
