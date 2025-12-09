# Orion
Agent IA WhatsApp pour la preparation aux concours de la fonction publique au Burkina Faso.

## Stack
- **Backend**: FastAPI, PostgreSQL, Redis, Celery
- **Pipeline**: OCR (MinerU, Qwen-VL), Embeddings, Milvus
- **WhatsApp**: Twilio API
- **Deploy**: Docker

## Structure
```
orion/
├── backend/          # api fastapi
│   └── app/
│       ├── api/      # routes
│       ├── core/     # db, security
│       ├── models/   # orm
│       ├── schemas/  # pydantic
│       ├── services/ # logique metier
│       └── tasks/    # celery
├── pipeline/         # ingestion docs
│   ├── ocr/          # extraction texte
│   ├── parsers/      # parsing qcm
│   └── indexer/      # embeddings, vector db
├── frontend/         # (a venir) interface utilisateur
├── admin/            # (a venir) dashboard admin
└── ocr-bench/        # tests ocr (sprints 1-2)
```

## Setup

```bash
# copier le fichier env
cp env.example .env

# lancer les services
docker-compose up -d

# api disponible sur http://localhost:8000
```

## Dev

```bash
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload
```

## Equipe

Projet CarrOpps - Burkina Faso
