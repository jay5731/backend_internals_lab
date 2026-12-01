import os
import psycopg
from dotenv import load_dotenv

load_dotenv()
DB_URL=os.getenv("DB_URL")

def connect():
    return psycopg.connect(DB_URL,autocommit=True)#every statement saves immediately,no commit needed

def make_orders_db(cur,rows=200_000):
    cur.execute("DROP TABLE IF EXISTS orders")
    cur.execute("CREATE TABLE orders(id int,user_id int,product_id int)")
    cur.execute("""
        INSERT INTO orders
        SELECT i,(random()*99)::int,(random()*99)::int  
        FROM generate_series(1,%s) AS i
    """,(rows,))
    cur.execute("ANALYZE orders")
#i=id,a random number from 0 to 99 used for user_id and product_id,
def show_plan(cur,sql):
    cur.execute("EXPLAIN "+sql)
    for row in cur.fetchall():
        print(" ",row[0])