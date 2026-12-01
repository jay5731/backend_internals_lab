import threading
import time
import psycopg2
import os
from dotenv import load_dotenv
load_dotenv()
DB_URL = os.getenv("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/postgres")
def connect():
    return psycopg2.connect(DB_URL)
def setup():
    conn=connect()
    cur=conn.cursor()
    cur.execute("SET lock_timeout='3s'")
    cur.execute("DROP TABLE IF EXISTS items")
    cur.execute("CREATE TABLE items (id int PRIMARY KEY,qty int)")
    cur.execute("INSERT INTO items VALUES (1,10),(2,10)")
    conn.commit()
    conn.close()

#ROW LOCK
#two customers hitting shop at the same time
setup()
a=connect()
b=connect()
cur_a=a.cursor()
cur_b=b.cursor()
cur_b.execute("SET lock_timeout='1s'")#if i wait for longer than this,raise an error
#a locks the row
cur_a.execute("SELECT * FROM items WHERE id=1 FOR UPDATE")
#b is doing plain reading
cur_b.execute("SELECT * FROM items")
print("B plain read:",cur_b.fetchall())
try:
    cur_b.execute("SELECT * FROM items WHERE id=1 FOR UPDATE NOWAIT")#NOWAIT=fail if it locked ,dont wait
except Exception as e:
    b.rollback()
    print("b blocked:",e)

a.commit()


cur_b.execute("SELECT * FROM items WHERE id=1 FOR UPDATE NOWAIT")
print("B after A commit:",cur_b.fetchall())#fetching after a committed
b.commit()


#TABLE LOCK(ACCESS EXCLUSIVE,strong lock)
cur_b.execute("SET lock_timeout='1s'")
cur_a.execute("LOCK TABLE items in ACCESS EXCLUSIVE MODE")
try:
    cur_b.execute("SELECT * FROM items")#reading is also prevented alongside writing
    print("B read worked (unexpected)")
except Exception as e:
    b.rollback()
    print("B blocked:",e)

a.commit()

#TABLE LOCK(SHARE,weak lock)
cur_b.execute("SET lock_timeout='1s'")
cur_a.execute("LOCK TABLE items IN SHARE MODE")
cur_b.execute("SELECT * FROM items")#can read
print("B reading",cur_b.fetchall())
try:
    cur_b.execute("UPDATE items SET qty=qty-1 WHERE id=2")#but cannot write
    print("B update worked(unexpected)")
except Exception as e:
    print("B blocked:",e)

b.rollback()
a.commit()
a.close()
b.close()

#deadlock(both sides are stuck waiting)
def worker(name,first,second):
    conn=connect()
    cur=conn.cursor()
    try:
        cur.execute("SELECT * FROM items WHERE id=%s FOR UPDATE",(first,))#first fills %s
        time.sleep(1)
        cur.execute("SELECT * FROM items WHERE id=%s FOR UPDATE",(second,))        
        conn.commit()
        print(name,'done')
    except Exception as e:
        conn.rollback()
        print(name,'killed',e)
    conn.close()

def run_both(a_first,a_second,b_first,b_second):
    setup()
    t1=threading.Thread(target=worker,args=("A",a_first,a_second))#runs worker in the background so a and b run together
    t2=threading.Thread(target=worker,args=("B",b_first,b_second))
    t1.start()
    t2.start()
    t1.join()#runs the function after the choosing is done
    t2.join()

print("----opposite order-----")
run_both(1,2,2,1)

print("-----same order-------")
run_both(1,2,1,2)

#Advisory locks
def try_lock(cur,key):
    cur.execute("SELECT pg_try_advisory_lock(%s)",(key,))
    return cur.fetchone()[0]

def unlock(cur,key):
    cur.execute("SELECT pg_advisory_unlock(%s)",(key,))
    return cur.fetchone()[0]

def advisory_demo():
    a=connect()
    ca=a.cursor()
    b=connect()
    cb=b.cursor()

    print("A tries 42:",try_lock(ca,42))
    print("B tries 42:",try_lock(cb,42))
    print("A unlocks 42:",unlock(ca,42))
    print("B retries:",try_lock(cb,42))

advisory_demo()