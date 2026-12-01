import psycopg2
from dotenv import load_dotenv

load_dotenv()
import os
DB_URL = os.getenv("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/postgres")
def connect():
    return psycopg2.connect(DB_URL)

conn=connect()
conn.autocommit=True
cur=conn.cursor()

def one(sql,params=None):
    cur.execute(sql,params)
    return cur.fetchone()[0]

def lsn():#Log sequence number
    return one("SELECT pg_current_wal_insert_lsn()")#looks at postgres's wal and returns the exact page and line number it is writing to

def wal_bytes_since(start):#how many wal bytes are written since the start
    return int(one("SELECT pg_wal_lsn_diff(pg_current_wal_insert_lsn(),%s)",(start,)))#gives the difference of bytes by checking the new page and line number.
#only for checking the current settings of postgres
for name in ['fsync','wal_sync_method','full_page_writes','synchronous_commit','data_checksums']:
    print("1A",name,"=",one(f"SHOW {name}"))


cur.execute("DROP TABLE IF EXISTS wal_demo")
cur.execute("CREATE TABLE wal_demo (id int PRIMARY KEY, note text)")
# 7 fat rows (~700 bytes each) so they fill most of one 8 kB page
cur.execute("INSERT INTO wal_demo SELECT g, repeat('x', 700) FROM generate_series(1, 7) g")


def update_and_measure(row_id):
    start=lsn()
    cur.execute("UPDATE wal_demo SET note=note|| '!' WHERE id=%s",(row_id,))
    return wal_bytes_since(start)

cur.execute("CHECKPOINT")#flushes dirty ram pages to disk
print("2A first update after a checkpoint:",update_and_measure(1),'bytes')
print("2B second update,same page:      ",update_and_measure(2),'bytes')
cur.execute("CHECKPOINT")
print("2C first update after new checkpoint:",update_and_measure(3),'bytes')

#Shows Postgres can detect corrupted pages using checksums
cur.execute("CREATE EXTENSION IF NOT EXISTS pageinspect")#pageinspect lets you peek at raw bytes and headers from SQL


def page_checksum():
    return one("SELECT page_checksum(get_raw_page('wal_demo',0),0)")

print("3A data_checksums =",one("SHOW data_checksums"))#checks if a feature exists or not on this cluster
before=page_checksum()
cur.execute("UPDATE wal_demo SET note=note || '?' WHERE id='4'")
after=page_checksum()
print("3B checksum before:",before,'after:',after)

#Not everything gets WAL logged(like temporary files)
cur.execute("SET work_mem='64kB'")
start=lsn()
cur.execute("EXPLAIN (ANALYZE, COSTS OFF) SELECT g FROM generate_series(1, 200000) g ORDER BY random()")
#generating 200,000 random numbers and sorting them.Because the size is too big for 64kb,postgres puts extra data in temporary file
for(line,) in cur.fetchall():
    if "Sort Method" in line:
        print("4A",line.strip())
print("4B bytes written by the big sort:",wal_bytes_since(start))#checking how much of the wal was written
