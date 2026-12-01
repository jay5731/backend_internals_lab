import psycopg2

import os
from dotenv import load_dotenv
load_dotenv()
DB_URL = os.getenv("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/postgres")
def connect():
    return psycopg2.connect(DB_URL,)

def setup():
    conn=connect()
    cur=conn.cursor()
    cur.execute("DROP TABLE IF EXISTS wallet")
    cur.execute("CREATE TABLE wallet(name text PRIMARY KEY,balance int)")
    cur.execute("INSERT INTO WALLET VALUES ('jay',100),('aman',100)")
    conn.commit()
    conn.close()

def balances():
    conn=connect()
    cur=conn.cursor()
    cur.execute("SELECT name,balance FROM wallet ORDER BY name")
    rows=cur.fetchall()
    conn.close()
    return rows

def transfer(amount,crash):
    conn=connect()
    cur=conn.cursor()
    try:#deduct the money from jays account
        cur.execute("UPDATE wallet SET balance=balance-%s WHERE name='jay'",(amount,))

        if crash:#if server is crashing
            raise Exception('server died')
#deposit money to aman's account,(amount is a placeholder for %s)
        cur.execute("UPDATE wallet SET balance=balance+%s WHERE name='aman'",(amount,))

        conn.commit()#everything works
    except Exception:
        conn.rollback()#undoes 
    finally:
        conn.close()#closes the connection

if __name__=='__main__':
    setup()
    transfer(30,crash=True)
    print(balances())
    transfer(30,crash=False)
    print(balances())


