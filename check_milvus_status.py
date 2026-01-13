
import sys
import os

# Ajout des chemins pour les modules
sys.path.append(os.path.abspath("backend"))
sys.path.append(os.path.abspath("pipeline"))

from pipeline.indexer.vector_store import vector_store
from pymilvus import Collection

def check_milvus():
    print("=" * 50)
    print("VERIFICATION DU CONTENU MILVUS")
    print("=" * 50)

    if not vector_store.connected:
        print("❌ Impossible de se connecter à Milvus.")
        return

    collection_name = vector_store.collection_name
    print(f"✅ Connecté à Milvus. Collection cible : '{collection_name}'")

    if not vector_store.count():
        print("⚠️ La collection semble vide ou n'existe pas encore.")
        return

    # 1. Nombre total d'éléments
    total = vector_store.count()
    print(f"📊 Nombre total de questions indexées : {total}")

    # 2. Aperçu des données
    if total > 0:
        print("\n🔍 Aperçu des 5 premières entrées :")
        try:
            # On charge la collection pour pouvoir requêter
            collection = Collection(collection_name)
            collection.load()
            
            # On récupère quelques IDs ou une recherche simple
            results = collection.query(
                expr="", 
                output_fields=["content", "subject", "difficulty"],
                limit=5
            )
            
            for i, res in enumerate(results, 1):
                print(f"  {i}. [{res.get('subject')}] {res.get('content')[:100]}...")
                
        except Exception as e:
            print(f"Erreur lors de la lecture des données : {e}")

    print("=" * 50)

if __name__ == "__main__":
    check_milvus()
