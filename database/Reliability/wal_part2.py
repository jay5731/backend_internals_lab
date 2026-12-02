import psycopg2
import time
from dotenv import load_dotenv
load_dotenv()
import os
DB_URL = os.getenv("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/postgres")
def connect():
    return psycopg2.connect(DB_URL)

conn=connect()
conn.autocommit=True
cur=conn.cursor()

def one(sql):
    cur.execute(sql)
    return cur.fetchone()[0]

def lsn_diff(a,b):
    return one(f"SELECT pg_wal_lsn_diff('{a}','{b}')")

cur.execute("DROP TABLE IF EXISTS w2")
cur.execute("CREATE TABLE w2 (id serial PRIMARY KEY, note text)")

#Data checksums
print("4A data_checksums:",one("SHOW data_checksums"))
cur.execute("""SELECT checksum_failures,checksum_last_failure 
FROM pg_stat_database WHERE datname=current_database() """)#Statistics for the checksums
print("4B failures so far:",cur.fetchone())

a = one("SELECT pg_current_wal_lsn()")
cur.execute("INSERT INTO w2 (note) VALUES ('x')")
b = one("SELECT pg_current_wal_lsn()")
print("5A WAL bytes, 1 insert:", lsn_diff(b, a))

#WAL,inserting 1k rows and checking the difference in bytes
a=one("SELECT pg_current_wal_lsn()")
cur.execute("INSERT INTO w2(note) SELECT 'row' || g FROM generate_series(1,1000)g")
b=one("SELECT pg_current_wal_lsn()")
print("5B wal bytes,1000 rows:",lsn_diff(b,a))

print("5C wal file:",one("SELECT pg_walfile_name(pg_current_wal_lsn())"),
      "| segment size:",one("SHOW wal_segment_size"))

#How much WAL a crash would have to replay (from last checkpoint to now)
def replay_distance():
    redo=one("SELECT redo_lsn FROM pg_control_checkpoint()")#last checkpoint
    now=one("SELECT pg_current_wal_lsn()")#now
    return lsn_diff(now,redo)

print("5D replay distance before CHECKPOINT:", replay_distance())
cur.execute("CHECKPOINT")
print("5D replay distance after CHECKPOINT:", replay_distance())

#Asynchronous commit

#How long it takes to insert n rows one by one into your database
def timed_inserts(n):
    t=time.time()
    for i in range(n):
        cur.execute("INSERT INTO w2(note) VALUES ('t')")
    return round(time.time()-t,2)

cur.execute("SET synchronous_commit = on")
print("6A on :", timed_inserts(300))
cur.execute("SET synchronous_commit = off")
print("6B off:", timed_inserts(300))
#WAL written to RAM but not flushed to the disk yet
def lag():
    return one("""
SELECT pg_wal_lsn_diff(pg_current_wal_insert_lsn(),
pg_current_wal_flush_lsn())""")

cur.execute("SET synchronous_commit = on")
cur.execute("INSERT INTO w2 (note) VALUES ('c')")
print("6C on, unflushed bytes right after commit:", lag())

cur.execute("SET synchronous_commit = off")
cur.execute("INSERT INTO w2 (note) VALUES ('c')")
print("6C off, unflushed bytes right after commit:", lag())
time.sleep(0.7)
print("6C off,unflushed bytes after 0.7s:",lag())


cur.execute("SET synchronous_commit=on")
conn.autocommit=False
cur.execute("SET LOCAL synchronous_commit=off")#Use local to override settings only for this transaction
print("6D inside transaction:",one("SHOW synchronous_commit"))
cur.execute("INSERT INTO w2 (note) VALUES ('d')")
conn.commit()
print("6D after commit:",one("SHOW synchronous_commit"))#Turns back to on because the transaction is over

conn.autocommit=True
cur.execute("DROP TABLE w2")
conn.close()