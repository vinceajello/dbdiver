
import psycopg2
import psycopg2.extras
import chromadb
from tqdm import tqdm
from sentence_transformers import SentenceTransformer
import os
import shutil

from dotenv import load_dotenv

load_dotenv()

PG_HOST = os.getenv('PG_HOST', None)
PG_PORT = os.getenv('PG_PORT', None)
PG_USER = os.getenv('PG_USER', None)
PG_PASSWORD = os.getenv('PG_PASSWORD', None)
PG_DB_NAME = os.getenv('PG_DB_NAME', None)

persist_dir = "./chroma_db"

model = SentenceTransformer("./finetuning/custom_embedding_model")

class CustomEmbeddingFunction:
    
    def __call__(self, input):
        return model.encode(input).tolist()
    
    def name(self):
        return "custom-sentence-transformer"
    
embed_fn = CustomEmbeddingFunction()

def get_databases():

    conn = psycopg2.connect(dbname=PG_DB_NAME, user=PG_USER, password=PG_PASSWORD, host=PG_HOST, port=PG_PORT)
    with conn.cursor() as cur:
        cur.execute(f"SELECT datname FROM pg_database WHERE datistemplate = false AND datname NOT IN ('{PG_DB_NAME}')")
        dbs = [row[0] for row in cur.fetchall()]
    conn.close()
    return dbs

def get_all_columns(dbname):

    columns = []
    try:
        conn = psycopg2.connect(dbname=dbname, user=PG_USER, password=PG_PASSWORD, host=PG_HOST, port=PG_PORT)
        with conn.cursor(cursor_factory=psycopg2.extras.DictCursor) as cur:
            cur.execute("""
                SELECT table_schema, table_name, column_name
                FROM information_schema.columns
                WHERE table_schema NOT IN ('pg_catalog', 'information_schema')
            """)
            for row in cur.fetchall():
                columns.append({
                    'database': dbname,
                    'schema': row['table_schema'],
                    'table': row['table_name'],
                    'column': row['column_name']
                })
        conn.close()
    except Exception as e:
        print(f"[WARN] Fail to connect to {dbname}: {e}")
    return columns

def populate_chroma(columns):

    client = chromadb.PersistentClient(path=persist_dir)
    collection = client.get_or_create_collection("columns", embedding_function=embed_fn)
        
    for col in tqdm(columns, desc="Populating ChromaDB...", unit="column"):
        
        # doc_id = f"{col['database']}.{col['schema']}.{col['table']}.{col['column']}"
        
        metadata = {
            "database": col['database'],
            "schema": col['schema'],
            "table": col['table']
        }

        collection.add(
            documents=[col['column']],
            metadatas=[metadata],
            # ids=[doc_id]
            ids=[col['column']]
        )

    print(f"{len(columns)} columns had been inserted into ChromaDB. Database stored in {persist_dir}")

if __name__ == "__main__":
    all_columns = []
    dbs = get_databases()
    for db in dbs:
        all_columns.extend(get_all_columns(db))

    if os.path.exists(persist_dir):
        shutil.rmtree(persist_dir)

    if all_columns:
        populate_chroma(all_columns)
    else:
        print("No columns found")
