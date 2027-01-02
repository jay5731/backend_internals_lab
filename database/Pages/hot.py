import os

import psycopg2
from dotenv import load_dotenv

load_dotenv()
DB_URL = os.getenv("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/postgres")

conn = psycopg2.connect(DB_URL)
conn.autocommit = True  # each statement commits on its own
cur = conn.cursor()

def run(sql, show=False):
    cur.execute(sql)
    if show:
        print(cur.fetchone())
run("DROP TABLE IF EXISTS hot_demo")
run("CREATE TABLE hot_demo (id int PRIMARY KEY, status text, note text)")
run("INSERT INTO hot_demo VALUES (1, 'new', 'a')")

#update a column with NO index
run("UPDATE hot_demo SET note='b' WHERE id=1")
run("SELECT pg_stat_force_next_flush()")
run("SELECT n_tup_upd,n_tup_hot_upd FROM pg_stat_user_tables WHERE relname='hot_demo'",show=True)

#creating an index
run("CREATE INDEX on hot_demo(status)")
run("UPDATE hot_demo SET status='paid' WHERE id=1")
run("SELECT pg_stat_force_next_flush()")
run("SELECT n_tup_upd,n_tup_hot_upd FROM pg_stat_user_tables WHERE relname='hot_demo'",show=True)

cur.close()
conn.close()
