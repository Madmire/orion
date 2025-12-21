import boto3
import os
import tempfile
import json
from pathlib import Path
from botocore.exceptions import ClientError

from ocr.router import process_document
from parsers.quiz_parser import quiz_parser
from utils.config import setting

class S3BatchProcessor:
    """
    Classe responsable du traitement par lots des fichiers S3 :
    Lister, récupérer les métadonnées, télécharger vers un fichier temporaire, 
    simuler le parsing, et supprimer l'objet S3 après succès.
    """
    
    def __init__(self, bucket_name : str, aws_access_key_id: str, aws_secret_access_key: str, aws_region: str):
        """
        Initialise le processeur avec le nom du bucket et crée le client S3.
        """
        self.bucket_name = bucket_name
        self.aws_region = aws_region
        # Crée un client S3
        self.s3_client = boto3.client(
            "s3",
            region_name=self.aws_region,
            aws_access_key_id=aws_access_key_id,
            aws_secret_access_key=aws_secret_access_key
        )
        print(f"Processeur initialisé pour le bucket : {self.bucket_name} ({self.aws_region})")

    
    def _process_single_file(self, object_key: str):
        """
        Traite un seul objet S3 : récupère les métadonnées, télécharge, parse et supprime.
        """
        print(f"\n--- Traitement du fichier : {object_key} ---")
        temp_file_path = None # Initialiser en dehors du try/with

        try:
            # 1. Récupérer les métadonnées (HEAD_OBJECT)
            head_response = self.s3_client.head_object(Bucket=self.bucket_name, Key=object_key)
            metadata = head_response.get('Metadata', {})
            
            # Récupération sécurisée des métadonnées (les clés sont en minuscules par défaut)
            file_type = metadata.get('doc_type', 'INCONNU').upper()
            
            print(f"[INFO] Métadonnées: Type={file_type}")

            
            # 2. Création et Téléchargement vers un fichier temporaire
            # On utilise le suffixe basé sur le file_type si possible
            suffix = f".{file_type.lower()}" if file_type != 'INCONNU' else ""
            
            with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp_file:
                temp_file_path = tmp_file.name
                
                # Téléchargement S3 vers ce fichier temporaire
                self.s3_client.download_fileobj(self.bucket_name, object_key, tmp_file)
                print(f"   [INFO] Fichier téléchargé vers : {temp_file_path}")

            # 3. Exécuter l'OCR et le Parsing
            path = Path(temp_file_path)

            # process_document gère le routage vers le bon modèle OCR
            ocr_result = process_document(path, int(file_type))
            
            # Il prend le texte brut ou le dict de l'OCR, appelle le LLM final et sauvegarde
            save_result = quiz_parser.parse_and_save(ocr_result)
            
            # 4. Suppression conditionnelle
            # On vérifie si le parsing et la sauvegarde ont réussi
            if save_result.get("status") == "success":
                print(f"   [SUCCÈS] Parsing et sauvegarde réussis. {save_result.get('count', 0)} questions extraites.")
                self.s3_client.delete_object(Bucket=self.bucket_name, Key=object_key)
                print(f"   [SUCCÈS] Fichier S3 '{object_key}' supprimé.")
            else:
                print(f"   [AVERTISSEMENT] Parsing échoué. Fichier S3 '{object_key}' conservé pour inspection.")

        except ClientError as e:
            error_code = e.response['Error']['Code']
            print(f"   [ERREUR AWS] Problème avec {object_key}: {error_code} - {e}")
        except Exception as e:
            print(f"   [ERREUR FATALE] Problème inattendu lors du traitement de {object_key}: {e}")
        
        finally:
            # 5. NETTOYAGE OBLIGATOIRE du fichier local
            if temp_file_path and os.path.exists(temp_file_path):
                os.remove(temp_file_path)
                print("   [CLEANUP] Fichier temporaire local supprimé.")

    def traiter_tout_le_bucket(self):
        """
        Fonction principale qui itère sur tous les objets du bucket en utilisant la pagination.
        """
        print(f"Démarrage de la recherche des objets dans '{self.bucket_name}'...")
        
        paginator = self.s3_client.get_paginator('list_objects_v2')
        page_iterator = paginator.paginate(Bucket=self.bucket_name)

        compteur = 0

        try:
            for page in page_iterator:
                if 'Contents' not in page:
                    continue

                for obj in page['Contents']:
                    # Ignorer les dossiers ou les objets de taille nulle
                    if obj['Size'] > 0:
                        self._process_single_file(obj['Key'])
                        compteur += 1
                    else:
                        # Souvent, la clé du bucket elle-même (ex: 'dossier/')
                        print(f"   [INFO] Objet ignoré (taille nulle) : {obj['Key']}")
                        
            if compteur == 0:
                print("\nLe traitement est terminé. Aucun nouveau fichier à traiter trouvé.")
            else:
                print(f"\nLe traitement est terminé. Total de fichiers traités : {compteur}")
                
        except Exception as e:
            print(f"\nUne erreur critique est survenue lors de la pagination S3 : {e}")


    def upload_avec_metadata(self, file_path,doc_type):
        """
        Upload un fichier sur S3 avec des métadonnées personnalisées.
        """
        # Initialisation du client S3
    
        try:
            # Définition des métadonnées personnalisées
            # Note : AWS ajoute automatiquement le préfixe 'x-amz-meta-' à ces clés
            metadata = {
                'doc_type': doc_type,
            }
    
            print(f"Envoi de {file_path} vers {self.bucket_name}...")
            object_name = os.path.basename(file_path)
    
            # Upload du fichier
            self.s3_client.upload_file(
                file_path, 
                self.bucket_name, 
                object_name,
                ExtraArgs={'Metadata': metadata} # <--- C'est ici que ça se passe
            )
    
            print("Upload réussi avec les métadonnées.")
            return True
    
        except ClientError as e:
            print(f"Erreur lors de l'upload : {e}")
            return False


s3_batch_processor = S3BatchProcessor(setting.bucket_name, setting.aws_access_key_id,setting.aws_secret_access_key, setting.aws_region)