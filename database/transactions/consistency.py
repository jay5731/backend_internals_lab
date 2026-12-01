import psycopg2
from psycopg2 import errors
import threading
import time
import os
from dotenv import load_dotenv
load_dotenv()
DB_URL = os.getenv("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/postgres")
def connect():
    return psycopg2.connect(DB_URL)

MAX_TRIES=3

#EXPERIMENT 1(ALICE AND BOB ON CALL:RULE AT LEAST ONE OF THEM SHOULD STAY ON CALL)
def setup():
    conn=connect()
    cur=conn.cursor()
    cur.execute("DROP TABLE IF EXISTS doctors")
    cur.execute("CREATE TABLE doctors (name text PRIMARY KEY,on_call boolean)")
    cur.execute("INSERT INTO doctors VALUES ('alice',true),('bob',true)")
    conn.commit()
    conn.close()

def go_off_call(name,level):
    conn=connect()
    cur=conn.cursor()
    try:
        cur.execute(f"SET TRANSACTION ISOLATION LEVEL {level}")
        cur.execute("SELECT count(*) FROM doctors WHERE on_call")
        count=cur.fetchone()[0]
        time.sleep(1)#both doctors wait for one second and then cut off the call
        if count>=2:
            cur.execute("UPDATE doctors SET on_call=false WHERE name=%s",(name,))
        conn.commit()
        print(name,'done')
    finally:
        conn.close()
#Launch both on parallel threads and checks repeatable read and serializable
def run_pair(level):
    setup()
    t1=threading.Thread(target=go_off_call,args=('alice',level))
    t2=threading.Thread(target=go_off_call,args=('bob',level))
    t1.start()#t1 and t2 launch together,forces them to collide at the same time
    t2.start()
    t1.join()#pause and wait until Alice and Bob are completely finished
    t2.join()
    conn=connect()
    cur=conn.cursor()
    cur.execute("SELECT count(*) FROM doctors WHERE on_call")#used to check the final count
    conn.close()


#FOR UPDATE
def setup_stock():
    conn = connect()
    cur = conn.cursor()
    cur.execute("DROP TABLE IF EXISTS stock")
    cur.execute("CREATE TABLE stock (id int PRIMARY KEY, qty int)")
    cur.execute("INSERT INTO stock VALUES (1, 1)")
    conn.commit()
    conn.close()

def b_work():
    b=connect()
    cb=b.cursor()
    cb.execute("UPDATE STOCK SET qty=qty-1 WHERE id=1")#Waits for A's lock
    b.commit()
    print("B update went through")
    b.close()

def waiting_room():
    setup_stock()
    a=connect()
    ca=a.cursor()
    ca.execute("SELECT * FROM stock WHERE id=1 FOR UPDATE")
    t=threading.Thread(target=b_work)# b trying to run at the same time
    t.start()
    time.sleep(1)#A is doing this because it is giving time for B to reach its UPDATE and get stuck
    print("B still waiting?",t.is_alive())
    a.commit()
    t.join()
    ca.execute("SELECT qty FROM stock WHERE id=1")
    print("final qty:",ca.fetchone()[0])
    a.close()


def go_off_call_with_retry(name,level):#retry when the winner has finished
    for attempt in range(1,MAX_TRIES+1):
        try:
            go_off_call(name,level)
            print(name,'done on attempt',attempt)
            return True
        except(errors.SerializationFailure,errors.DeadlockDetected):#two transactions hitting at the same time
            print(name,'conflict, attempt',attempt)
            time.sleep(0.1)
    print(name,'gave up') 
    return False
if __name__ == "__main__":
    for level in ("REPEATABLE READ", "SERIALIZABLE"):
        print("---", level)
        run_pair(level)
    print("--- waiting room")
    waiting_room()




        