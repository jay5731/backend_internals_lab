import psycopg2

import os
from dotenv import load_dotenv
load_dotenv()
DB_URL = os.getenv("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/postgres")
def connect():
    return psycopg2.connect(DB_URL)
def show_plan(cur,sql,params):
    cur.execute("EXPLAIN "+sql,params)
    for row in cur.fetchall():
        print(row[0])
    print()

def analyse(cur,sql):
    cur.execute("EXPLAIN (ANALYZE,BUFFERS) "+sql)
    for row in cur.fetchall():
        print(row[0])
    print()

def setup(cur):
    cur.execute("DROP TABLE IF exists orders,users")
    cur.execute("CREATE TABLE users(id serial PRIMARY KEY,name text)")
    cur.execute("CREATE TABLE orders(id serial PRIMARY KEY,user_id int,status text,amount int)")
    cur.execute("INSERT INTO users(name) SELECT 'u' || g from generate_series(1,1000) g")#makes 1000 rows
    cur.execute("""INSERT INTO orders(user_id,status,amount)
    SELECT g%1000+1,
    CASE WHEN g%50=0 THEN 'refunded' ELSE 'paid' END,
    g%500
    FROM generate_series(1,100000)g""")
    cur.execute("ANALYZE")

def part1(cur):
    show_plan(cur,"SELECT * FROM orders",None)

def part2(cur):
    cur.execute("CREATE INDEX idx_status ON orders(status)")
    cur.execute("ANALYZE")
    q_many="SELECT * FROM orders WHERE status ='paid'"
    q_few="SELECT * FROM orders WHERE status='refunded'"
    q_one="SELECT * FROM orders WHERE id=5"
    for q in (q_many,q_few,q_one):
        show_plan(cur,q,None)
#what happens with join and without join
def part3(cur):
    q="""SELECT * FROM orders JOIN users on users.id=orders.user_id
    WHERE user_id<10"""#planner picks its cheapest method
    show_plan(cur,q,None)
    cur.execute("SET enable_hashjoin=off")#pick another method than this
    show_plan(cur,q,None)
    cur.execute("SET enable_nestloop=off")#again pick another method than this
    show_plan(cur,q,None)
    cur.execute("RESET ALL")
#Does the multicolumn index remove the filtering step
def part4(cur):
    cur.execute("CREATE INDEX idx_users ON orders (user_id)")#single column index
    cur.execute("ANALYZE")
    q="SELECT * FROM orders WHERE user_id =5 AND status='refunded'"
    analyse(cur,q)
    cur.execute("CREATE INDEX idx_user_status ON orders(user_id,status)")#multi column index
    cur.execute("ANALYZE")
    analyse(cur,q)


def part5(cur,conn):
    conn.commit()

    analyse(cur,"UPDATE orders SET amount=0 WHERE id<=1000")#Does explain analyse do the update
    cur.execute("SELECT count(*) FROM orders WHERE amount=0")#update being checked
    print("zero rows after analyse:",cur.fetchone()[0])
    conn.rollback()
    cur.execute("SELECT count(*) FROM orders WHERE amount=0")
    print("zero rows after undo:",cur.fetchone()[0])

    cur.execute("DROP TABLE IF exists tiny")
    cur.execute("CREATE TABLE tiny (id int PRIMARY KEY)")
    cur.execute("INSERT INTO tiny SELECT generate_series(1, 5)")
    cur.execute("ANALYZE")#collects information
    show_plan(cur,"SELECT * FROM tiny WHERE id=3",None)

if __name__ == "__main__":
    conn = connect()
    cur = conn.cursor()
    setup(cur)
    part1(cur)
    part2(cur)
    part3(cur)
    part4(cur)
    part5(cur, conn)
    conn.commit()
    conn.close()