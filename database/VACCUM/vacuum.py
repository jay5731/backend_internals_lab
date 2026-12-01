import time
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

def size():#return the size in bytes(one page=8kb)
    cur.execute("SELECT pg_relation_size('vac_t')")
    return cur.fetchone()[0]#returns the first item in a single row

def dead():
    time.sleep(1)#Stats update a bit late
    cur.execute("SELECT n_dead_tup FROM pg_stat_user_tables WHERE relname='vac_t'")#check the number of dead rows by delete and update
    return cur.fetchone()[0]

cur.execute("DROP TABLE IF EXISTS peek")
cur.execute("DROP TABLE IF EXISTS vac_t")
cur.execute("CREATE TABLE vac_t (id int, val int)")
cur.execute("INSERT INTO vac_t SELECT g,0 FROM generate_series(1,10000)g")
print('0 start    size:',size(),'dead:',dead())

#Update every row(rows get doubled)
cur.execute("UPDATE vac_t SET val=1")
print("1 update all size:",size(),'dead:',dead())

#Plain vacuum(dead rows get cleared)
cur.execute("VACUUM vac_t")
print("2 vacuum  size:",size(),'dead:',dead())

#Insert 10000 new rows
cur.execute("INSERT INTO vac_t SELECT g,0 FROM generate_series(1,10000)g")
print("3 insert size:",size(),'dead:',dead())

#VACUUM FULL ()
cur.execute("VACUUM FULL vac_t")
print("4 vacuum  full size:",size(),'dead:',dead())

#Autovacuum settings
cur.execute("SHOW autovacuum")
print("5 autovacuum:",cur.fetchone())
cur.execute("SHOW autovacuum_vacuum_threshold")
print('threshold:',cur.fetchone())
cur.execute("SHOW autovacuum_vacuum_scale_factor")
print(" scale factor:",cur.fetchone())

conn.close()