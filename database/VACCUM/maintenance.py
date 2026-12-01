import psycopg2

import os
from dotenv import load_dotenv
load_dotenv()

DB_URL = os.getenv("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/postgres")
def connect():
    return psycopg2.connect(DB_URL)

conn=connect()
conn.autocommit=True
cur=conn.cursor()

def one(sql):
    cur.execute(sql)
    return cur.fetchone()[0]

def idx_size():
    return one("SELECT pg_relation_size('rx_idx')")

#REINDEX
cur.execute("DROP TABLE IF EXISTS rx_t")
cur.execute("CREATE TABLE rx_t (id int)")
cur.execute("INSERT INTO rx_t SELECT g FROM generate_series(1, 200000) g")
cur.execute("CREATE INDEX rx_idx ON rx_t(id)")
print("1A fresh index size:",idx_size())

#DELETE 90 percent of the rows and Vacuum cleans them up
cur.execute("DELETE FROM rx_t WHERE id%10<>0")
cur.execute("VACUUM rx_t")
print("1B after delete +vacuum:",idx_size(),'rows_left:',one("SELECT count(*) FROM rx_t"))

cur.execute("REINDEX INDEX CONCURRENTLY rx_idx")
print("1C after reindex:",idx_size())

cur.execute("DROP TABLE rx_t")


for name in ['logging_collector','log_destination','log_directory',
             'log_filename','log_rotation_age','log_rotation_size']:
    print("2A",name,"=",one(f"SHOW {name}"))

print("2B current log file",one("SELECT pg_current_logfile()"))

print("2C rotate returned:",one('SELECT pg_rotate_logfile()'))
print("2D current log file:",one("SELECT pg_current_logfile()"))

conn.close()
