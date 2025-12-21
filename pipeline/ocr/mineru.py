"""
backend ocr utilisant mineru.
meilleur pour les docs de type 1 (reponses explicites sur la meme page).
"""
from pathlib import Path
import tempfile
from typing import List, Dict, Any
from mineru.cli.common import do_parse, read_fn

from ocr.base import BaseOCR


class MinerUOCR(BaseOCR):
    """implementation mineru pour l'extraction ocr."""
    
    def __init__(self, config: dict = None):
        self.config = config or {}
        # todo: initialiser mineru
    
    def extract(self, file_path: Path) -> Dict[str, Any]:


         with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)
            try:
                    
                do_parse(
                    output_dir=str(tmp_path),
                    pdf_file_names=[file_path.stem],
                    pdf_bytes_list=[read_fn(file_path)],
                    p_lang_list=["latin"], # doit etre enlever pour pipeline = "vlm" 
                    backend="pipeline", 
                    parse_method="auto",
                    f_dump_md=True,
                    f_dump_middle_json=False,
                    f_dump_model_output=False,
                    f_dump_orig_pdf=False,
                    f_dump_content_list=False,
                )
                """
                En production ou sur un GPU local, mettre pipeline="vlm" pour utiliser le modèle vision-langage qui offre de meilleures performances.
                Et enlever p_lang_list car non supporté par ce pipeline.
                """
                md_file = tmp_path / file_path.stem / "auto" / f"{file_path.stem}.md"
    
                if md_file.exists():
                    text_content = md_file.read_text(encoding="utf-8") if md_file.exists() else ""
                 
                    return {
                        "text": text_content,
                        "metadata": {}
                    }
    
                return {"error": "MinerU markdown non généré"}

            except Exception as e:
                # Toujours retourner un dictionnaire structuré en cas d'erreur
                return {
                    "error": f"error lors de l'extraction ocr du fichier {file_path.name} : {e}"
                }
            

mineru_ocr = MinerUOCR()