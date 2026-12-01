import psycopg2
from psycopg2 import errors

import os
from dotenv import load_dotenv
load_dotenv()

DB_URL = os.getenv("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/postgres")
def get_conn(level):
    c=psycopg2.connect(DB_URL)
    c.set_session(isolation_level=level)#read committed,repeatable read or serialization,sends to postgres
    return c

def setup():
    c=psycopg2.connect(DB_URL)
    c.autocommit=True
    cur=c.cursor()

    cur.execute("""
        DROP TABLE IF EXISTS accounts;
        CREATE TABLE accounts (id int PRIMARY KEY, balance int);
        INSERT INTO accounts VALUES (1, 100);
 
        DROP TABLE IF EXISTS doctors;
        CREATE TABLE doctors (name text PRIMARY KEY, on_call bool);
        INSERT INTO doctors VALUES ('alice', true), ('bob', true);
    """)
    c.close()
#Read committed and Repeatable read
def read_demo(level):
    setup()
    me=get_conn(level)#reader
    other=get_conn(level)#writer
    a,o=me.cursor(),other.cursor()

    a.execute("SELECT balance FROM accounts WHERE id =1")#selecting without committing
    print("my first read:",a.fetchone()[0])

    o.execute("UPDATE accounts SET balance=50 WHERE id =1")#updating and committing
    other.commit()

    a.execute("SELECT balance FROM accounts WHERE id =1")
    print('my second read:',a.fetchone()[0])#new changes will be seen

    me.rollback()
    me.close()
    other.close()

def write_skew(level):
    print(f"\n===={level}:two doctors leave at the same time")
    setup()
    alice=get_conn(level)
    bob=get_conn(level)
    ca,cb=alice.cursor(),bob.cursor()#different cursor for both otherwise both would see each other's changes immediately
#check calls on bob and alice
    ca.execute("SELECT count(*) FROM doctors WHERE on_call")
    cb.execute("SELECT count(*) FROM doctors WHERE on_call")
    print('alice sees:',ca.fetchone()[0],"|bob sees:",cb.fetchone()[0])

    ca.execute("UPDATE doctors SET on_call=false WHERE name='alice'")
    alice.commit()
    print('alice committed')

    try:
        cb.execute("UPDATE doctors SET on_call=false WHERE name='bob'")
        bob.commit()
        print('bob committed')
    except errors.SerializationFailure:#gets failure on serialization but passes on repeatable read
        bob.rollback()
        print('bob ABORTED(serialization failure,40001)')

    check = psycopg2.connect(DB_URL)
    cc=check.cursor()
    cc.execute("SELECT count(*) FROM doctors WHERE on_call")
    print("doctors on call at the end:",cc.fetchone()[0])
    check.close()
    alice.close()
    bob.close()

if __name__=='__main__':
    read_demo("READ COMMITTED")   # second read changes
    read_demo("REPEATABLE READ")  # second read stays same
    write_skew("REPEATABLE READ") # ends with 0 on call (bug)
    write_skew("SERIALIZABLE")    # bob aborted, 1 on call