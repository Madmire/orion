from huggingface_hub import InferenceClient
from utils.config import setting


class LLMCouncil:
    """
    Vote multi-LLM à partir de TEXTE (OCR)
    """
    def __init__(self, HF_TOKEN):
        self.models = [
            {
                "name": "qwen",
                "weight": 0.6,
                "client": InferenceClient(
                    model="Qwen/Qwen3-VL-235B-A22B-Instruct",
                    token=HF_TOKEN
                )
            },
            {
                "name": "internvl",
                "weight": 0.4,
                "client": InferenceClient(
                    model="OpenGVLab/InternVL3-1B",
                    token=HF_TOKEN
                )
            }
        ]

    def vote(self, text):
        votes = []

        prompt = f"""
Ce document ne contient AUCUNE réponse visible.

Tâches :
1. Extrais toutes les questions.
2. Propose la réponse la plus probable.
3. Justifie brièvement.
4. Indique un niveau de confiance.

Retourne un JSON strict.

DOCUMENT :
{text}
"""

        for m in self.models:
            try:
                res = m["client"].chat.completions.create(
                    messages=[{"role": "user", "content": prompt}],
                    max_tokens=900,
                    temperature=0.2
                )
                votes.append({
                    "model": m["name"],
                    "weight": m["weight"],
                    "output": res.choices[0].message.content
                })
            except Exception as e:
                votes.append({
                    "model": m["name"],
                    "weight": m["weight"],
                    "error": str(e)
                })

        return {
            "strategy": "llm-council",
            "votes": votes
        }
    

llm_council = LLMCouncil(setting.hf_token)