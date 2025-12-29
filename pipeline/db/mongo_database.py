# database.py
from pymongo import MongoClient
from pymongo.errors import ConnectionFailure
from typing import Optional
from contextlib import contextmanager
from utils.config import setting

class DatabaseConnection:
    def __init__(self, uri: str, db_name: str):
        self.uri = uri
        self.db_name = db_name
        self.client: Optional[MongoClient] = None

    def connect(self):
        """Établit la connexion à MongoDB."""
        if self.client is None:
            try:
                self.client = MongoClient(self.uri, tz_aware=True)
                # Test de connexion rapide
                self.client.admin.command('ping')
                print(f"Connected to MongoDB: {self.db_name}")
            except ConnectionFailure as e:
                raise ConnectionFailure(f"Error connecting to MongoDB: {e}")
        return self.client[self.db_name]

    @contextmanager
    def get_db(self):
        """Context manager pour utiliser la DB de manière sûre (auto-fermeture)."""
        db = self.connect()
        try:
            yield db
        finally:
            if self.client:
                self.client.close()
                print("MongoDB connection closed")
                self.client = None

    def store_data(self, collection_name: str, data: dict, validate: bool = True):
        """Fonction utilitaire pour stocker des données (séparée de l'extraction)."""
        with self.get_db() as db:
            collection = db[collection_name]
            document = data.copy()
            # Ajoute verify: false à l'ensemble du document avant l'insertion
            if validate:
                document['verify'] = False
                result = collection.insert_one(document)
                print(f"Document inserted with ID: {result.inserted_id}")
            else:
                result = collection.insert_many(document)
                print(f"Documents inserted with IDs: {result.inserted_ids}")


db_connection = DatabaseConnection(uri=setting.mongo_url, db_name=setting.db_name)