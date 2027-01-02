#Toast
import os

import psycopg2
from dotenv import load_dotenv

load_dotenv()
DB_URL = os.getenv("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/postgres")

conn = psycopg2.connect(DB_URL)
conn.autocommit = True
cur = conn.cursor()

def run(sql):
    cur.execute(sql)
    if cur.description:  # the statement returned rows
        for row in cur.fetchall():
            print(row)

RANDOM_BIG = "(SELECT string_agg(md5(random()::text), '') FROM generate_series(1, 3000))"

run("""DROP TABLE IF EXISTS toast_demo""")
run("""CREATE TABLE toast_demo (id int PRIMARY KEY, status text, payload text)""")

cur.execute("""
SELECT  reltoastrelid::regclass FROM pg_class
WHERE oid='toast_demo'::regclass""")
toast=cur.fetchone()[0]

CHUNKS = f"""SELECT count(*), max(chunk_id) FROM {toast}"""

run("""INSERT INTO toast_demo VALUES (1, 'new', repeat('a', 100000))""")
run("""SELECT id, pg_column_size(payload) FROM toast_demo""")
run(CHUNKS)

run(f"""INSERT INTO toast_demo VALUES (2, 'new', {RANDOM_BIG})""")
run("""SELECT id, pg_column_size(payload) FROM toast_demo ORDER BY id""")
run(CHUNKS)

run("UPDATE toast_demo SET status='paid' WHERE id=2")
run(CHUNKS)

run(f"""UPDATE toast_demo SET payload = {RANDOM_BIG} WHERE id = 2""")
run(CHUNKS)

run("""EXPLAIN(ANALYZE,SERIALIZE,BUFFERS)
SELECT id,status FROM toast_demo WHERE id=2""")

run("""
EXPLAIN(ANALYZE,SERIALIZE,BUFFERS)
SELECT * FROM toast_demo WHERE id=2""")

cur.close()
conn.close()

