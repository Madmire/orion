"""
Script pour créer les tables de la base de données.
"""

import sys
import os

sys.path.append(os.path.abspath("backend"))

from sqlalchemy import create_engine
from backend.app.config import get_settings
from backend.app.core.database import Base
from backend.app.models import quiz, user  # Import pour enregistrer les modèles

def create_tables():
    """Crée toutes les tables dans la base de données."""
    settings = get_settings()
    engine = create_engine(settings.database_url)
    
    print("📊 Création des tables...")
    Base.metadata.create_all(bind=engine)
    print("✅ Tables créées avec succès!")
    
    # Afficher les tables créées
    from sqlalchemy import inspect
    inspector = inspect(engine)
    tables = inspector.get_table_names()
    print(f"\n📋 Tables disponibles: {', '.join(tables)}")

if __name__ == "__main__":
    create_tables()
