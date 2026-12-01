import io
import time 
import psycopg2

import os
from dotenv import load_dotenv
load_dotenv()
DB_URL = os.getenv("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/postgres")
def connect():
    return psycopg2.connect(DB_URL)

N=20000
rows=[(i,i%1000,i%500) for i in range(N)] #(id,user_id,amount)


def copy_rows(cur,table,data):
    text="".join(f"{a}\t{b}\t{c}\n" for a,b,c in data)#converts a list of numbers into a spreadsheet
    cur.copy_expert(f"COPY {table} FROM STDIN",io.StringIO(text))#StringIO wraps into fake file in RAM


def load_insert(conn,cur):#one single insert per row
    for r in rows:
        cur.execute("INSERT INTO ld VALUES (%s,%s,%s)",r)
    conn.commit()

def load_copy(conn,cur):
    copy_rows(cur,'ld',rows)
    conn.commit()

def run(label,load,autocommit=False,unlogged=False,sync_off=False,index='none'):#used to test whether index on empty table is better or sorted table 
    conn=connect()
    conn.autocommit=autocommit
    cur=conn.cursor()
    if sync_off:
        cur.execute("SET synchronous_commit=OFF")

    cur.execute("DROP TABLE IF EXISTS ld")
    kind='UNLOGGED' if unlogged else""
    cur.execute(f"CREATE {kind} TABLE ld (id int,user_id int,amount int)")
    if index=='before':
        cur.execute("CREATE INDEX ld_idx on ld (user_id)")
    conn.commit()

    start=time.perf_counter()
    load(conn,cur)
    if index=='after':
        cur.execute("CREATE INDEX ld_idx on ld (user_id)")
        conn.commit()
    secs=time.perf_counter()-start

    cur.execute("SELECT relpersistence FROM pg_class WHERE relname='ld'")#to check whether a table is permanent or temporary
    print(f"{label:<40} {secs:6.2f}s   persistence={cur.fetchone()[0]}")
    conn.close()

print("=====Populating======")
run("1A autocommit,INSERT per row",load_insert,autocommit=True)
run("1B one transaction,INSERT per row",load_insert)
run("1C COPY",load_copy)

run("1D COPY,index created before",load_copy,index="before")
run("1E COPY,index created after",load_copy,index="after")

print("====Non durable====")
run("2A like 1A,synchronous_commit=off",load_insert,autocommit=True,sync_off=True)
run("2B COPY INTO UNLOGGED table",load_copy,unlogged=True)

conn=connect()
cur=conn.cursor()
for name in ['fsync','synchronous_commit','full_page_writes',#print out current postgres settings for this methods
             'wal_level','max_wal_size','checkpoint_timeout']:
    cur.execute(f"SHOW {name}")
    print(f"{name}={cur.fetchone()[0]}")
conn.close()

print("====real world cases====")
bad_rows=rows[:2000]+[rows[0]]+rows[2001:3000]

def try_load(label,autocommit):
    conn =connect()
    conn.autocommit = autocommit
    cur = conn.cursor()
    cur.execute("DROP TABLE IF EXISTS ld_safe")
    cur.execute("CREATE TABLE ld_safe "
                "(id int PRIMARY KEY, user_id int, amount int)")
    conn.commit()
    try:
        for r in bad_rows:
            cur.execute("INSERT INTO ld_safe VALUES(%s,%s,%s)",r)
        conn.commit()
    except Exception as e:
        conn.rollback()#without this ,postgres will not accept any other SQL statement
        print(f"{label}:failed with {type(e).__name__}")
    cur.execute("SELECT count(*) FROM ld_safe")
    print(f"{label}:rows left in table={cur.fetchone()[0]}")
    conn.close()

try_load("3A autocommit",autocommit=True)
try_load("3B one transaction",autocommit=False)

def staging_import():#How to add new rows while there are existing rows without any crashes
    conn = connect()
    cur = conn.cursor()
    cur.execute("DROP TABLE IF EXISTS orders_real")
    cur.execute("CREATE TABLE orders_real "
                "(id int PRIMARY KEY, user_id int, amount int)")
    copy_rows(cur, "orders_real", rows[:1000])
    conn.commit()

    new_batch=rows[500:1500]

    try:
        copy_rows(cur,'orders_real',new_batch)#copy has no skip duplicates button
        conn.commit()
    except Exception as e:
        conn.rollback()
        print(f" 3C direct COPY failed with {type(e).__name__}")

    cur.execute("CREATE TEMP TABLE staging (LIKE orders_real)")
    copy_rows(cur,'staging',new_batch)
    cur.execute("INSERT INTO orders_real SELECT * FROM staging "#Insert has skip duplicates button
                "ON CONFLICT (id) DO NOTHING")

    print(f" 3D rows inserted via staging={cur.rowcount}")
    conn.commit()

    cur.execute("SELECT count(*) FROM orders_real")
    print(f"3D rows in orders_real={cur.fetchone()[0]}")
    conn.close()

staging_import()