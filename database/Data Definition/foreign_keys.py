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

def run(sql, show=True):
    cur.execute(sql)
    if show and cur.description:
        for row in cur.fetchall():
            print("   ", row[0] if len(row) == 1 else row)

def try_run(sql):
    # runs a statement that may fail and prints the error instead of crashing
    try:
        run(sql)
        print("    worked")
    except Exception as e:
        print("    ERROR:", str(e).splitlines()[0])


for t in ['orders_restrict','orders_cascade','orders_setnull','orders_big','users']:
    run(f"DROP TABLE IF EXISTS {t} CASCADE",show=False)

run("CREATE TABLE users (id int PRIMARY KEY, name text)", show=False)
run("INSERT INTO users VALUES (1, 'asha'), (2, 'ravi')", show=False)

run("""CREATE TABLE orders_restrict(
id int PRIMARY KEY,user_id int REFERENCES users(id) ON DELETE RESTRICT)""",
show=False)
run("""CREATE TABLE orders_cascade (
         id int PRIMARY KEY, user_id int REFERENCES users(id) ON DELETE CASCADE)""", show=False)
run("""CREATE TABLE orders_setnull (
         id int PRIMARY KEY, user_id int REFERENCES users(id) ON DELETE SET NULL)""", show=False)
#foreign key blocks bad rows
print("\nPART 1: order for user 99 (does not exist)")
try_run("INSERT INTO orders_restrict VALUES (1,99)")

for t in ["orders_restrict", "orders_cascade", "orders_setnull"]:
    run(f"INSERT INTO {t} VALUES (10, 1)", show=False)

print("\nPART 2: delete user 1 while orders exist")
print("  RESTRICT table: delete user 1")
try_run("DELETE FROM users WHERE id = 1")#Blocked by restrict

run("DELETE FROM orders_restrict WHERE user_id = 1", show=False)#delete it manually from orders_restrict
run("DELETE FROM users WHERE id=1",show=False)
print("  after delete,rows left:")
print("  cascade-->")
run("SELECT * FROM orders_cascade")
print("  setnull-->")
run("SELECT * FROM orders_setnull")

#Foreign keys dont make an index on the child column
run("""CREATE TABLE orders_big (
         id int PRIMARY KEY, user_id int REFERENCES users(id))""", show=False)
run("INSERT INTO users SELECT g, 'u' || g FROM generate_series(3, 2000) g", show=False)
run("""INSERT INTO orders_big
       SELECT g, 3 + (g % 1998) FROM generate_series(1, 200000) g""", show=False)
run("ANALYZE orders_big", show=False)

print("\nPART 3a: orders of one user, no index on user_id")
run("EXPLAIN SELECT * FROM orders_big WHERE user_id=500")

run("CREATE INDEX ON orders_big (user_id)", show=False)
run("ANALYZE orders_big", show=False)
print("\nPART 3b: same query after CREATE INDEX")
run("EXPLAIN SELECT * FROM orders_big WHERE user_id=500")

conn.close()