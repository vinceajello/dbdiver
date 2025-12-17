
import os
import psycopg2
import psycopg2.extras
import sys
import chromadb
from tqdm import tqdm

from dotenv import load_dotenv

load_dotenv()

PG_HOST = os.getenv('PG_HOST', None)
PG_PORT = os.getenv('PG_PORT', None)
PG_USER = os.getenv('PG_USER', None)
PG_PASSWORD = os.getenv('PG_PASSWORD', None)
PG_DB_NAME = os.getenv('PG_DB_NAME', None)

VECTOR_DB_DIR = "./chroma_db"

def get_databases():

    conn = psycopg2.connect(dbname=PG_DB_NAME, user=PG_USER, password=PG_PASSWORD, host=PG_HOST, port=PG_PORT)
    with conn.cursor() as cur:
        cur.execute(f"SELECT datname FROM pg_database WHERE datistemplate = false AND datname NOT IN ('{PG_DB_NAME}')")
        dbs = [row[0] for row in cur.fetchall()]
    conn.close()
    return dbs

def find_column_in_db(dbname, column_name):

    results = []
    try:
        conn = psycopg2.connect(dbname=dbname, user=PG_USER, password=PG_PASSWORD, host=PG_HOST, port=PG_PORT)
        with conn.cursor(cursor_factory=psycopg2.extras.DictCursor) as cur:
            cur.execute("""
                SELECT table_schema, table_name
                FROM information_schema.columns
                WHERE column_name = %s
                AND table_schema NOT IN ('pg_catalog', 'information_schema')
            """, (column_name,))
            for row in cur.fetchall():
                results.append({'database': dbname, 'schema': row['table_schema'], 'table': row['table_name']})
        conn.close()
    except Exception as e:
        print(f"[WARN] Unable to connect to {dbname}: {e}")
    return results

def find_similar_columns(column_name, n_results=5):
    
    client = chromadb.PersistentClient(path=VECTOR_DB_DIR)
    collection = client.get_or_create_collection("columns")
    results = collection.query(query_texts=[column_name], n_results=n_results)
    similar = []
    for i, doc in enumerate(results["documents"][0]):
        similar.append({
            "column": doc,
            "id": results["ids"][0][i],
            "metadata": results["metadatas"][0][i],
            "distance": results["distances"][0][i] if "distances" in results else None
        })
    return similar

def main():

    if len(sys.argv) < 2:
        sys.exit(1)
    column_name = sys.argv[1]

    dbs = get_databases()
    found = []
    for db in dbs:
        found.extend(find_column_in_db(db, column_name))

    if found:
        print(f"\nFound '{column_name}' in the following tables:\n")
        for entry in found:
            print(f"{entry['database']}.{entry['schema']}.{entry['table']}")
    else:
        print(f"Column '{column_name}' not found in any table.")

    print("\nSimilar columns found using vetor database:\n")
    similar = find_similar_columns(column_name, n_results=5)
    for s in similar:
        meta = s["metadata"]
        print(f"{s['column']}  -->  {meta['database']}.{meta['schema']}.{meta['table']} (id: {s['id']})")

if __name__ == "__main__":
    main()
