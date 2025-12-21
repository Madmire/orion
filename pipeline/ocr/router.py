import time
from pathlib import Path

from ocr.mineru import mineru_ocr
from ocr.qwen_vl import Qwenlm_ocr
from ocr.llm_council import llm_council


def process_document(pdf_path: Path, doc_type: int):
    """
    doc_type :
    1 → réponses explicites même page
    2 → réponses cochées / surlignées
    3 → réponses à la fin
    4 → psychotechnique
    5 → aucune réponse → LLM council
    """

    start = time.time()

    if doc_type == 1:
        result = mineru_ocr.extract(pdf_path)
        model_used = "mineru"

    elif doc_type == 2:
        result = Qwenlm_ocr.extract_qcm(pdf_path)
        model_used = "qwen-vl"

    elif doc_type == 3:
        result_temp = mineru_ocr.extract(pdf_path)
        text = result_temp["text"]
        result = llm_council.vote(text)
        model_used = "mineru"

    elif doc_type == 4:
        result = Qwenlm_ocr.extract_psycho(pdf_path)
        model_used = "qwen-vl"

    elif doc_type == 5:
        result_temp = mineru_ocr.extract(pdf_path)
        text = result_temp["text"]
        result = llm_council.vote(text)
        model_used = "llm-council"

    else:
        result = {"error": "doc_type inconnu"}
        model_used = "unknown"
    
    # S'assurer que result est bien un dictionnaire avant d'ajouter des métadonnées
    if not isinstance(result, dict):
        result = {"output": result}
    
    result["metadata"]={
        "model_used": model_used,
        "processing_time_sec": round(time.time() - start, 2),
        "file": pdf_path.name,
        "doc_type": doc_type
    }

    return result