#CTE's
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

def show(title, sql):
    print(f"\n{title}")
    cur.execute(sql)
    for row in cur.fetchall():
        print("  ", row)

cur.execute("""
CREATE TEMP TABLE orders (id int, customer text, amount int, status text);
INSERT INTO orders VALUES
  (1,'Asha',500,'paid'), (2,'Ravi',200,'cancelled'), (3,'Asha',300,'paid'),
  (4,'Meena',900,'paid'), (5,'Ravi',100,'paid'), (6,'Meena',50,'cancelled');
CREATE TEMP TABLE archive (LIKE orders);
CREATE TEMP TABLE staff (id int, name text, boss_id int);
INSERT INTO staff VALUES (1,'Boss',NULL), (2,'Lead',1), (3,'Dev',2), (4,'Sales',1);
""")

show("1A offset page 2","SELECT id FROM orders ORDER BY id LIMIT 2 OFFSET 2")
show("1B keyset next page", "SELECT id FROM orders WHERE id > 4 ORDER BY id LIMIT 2")


show("2 bulk update","""
UPDATE orders SET amount=v.amount
FROM (VALUES(1,550),(99,10)) AS v(id,amount)
WHERE orders.id=v.id 
RETURNING orders.id,orders.amount
""")
#Plain CTE's
show("3 big customers","""
WITH totals AS(
SELECT customer ,sum(amount) AS total
FROM orders WHERE status='paid'
GROUP BY customer)
SELECT * FROM totals WHERE total>500 ORDER BY customer""")
#Recursive CTE queries,(start,union and repeating part)
show("4 org chart","""
WITH RECURSIVE tree AS(
SELECT id,name,1 AS level FROM staff WHERE boss_id IS NULL  
UNION ALL
SELECT s.id,s.name,t.level+1
FROM staff s JOIN tree t ON s.boss_id=t.id )
SELECT name,level FROM tree ORDER BY level,id""")
#Data modifying cte
show("5A move cancelled (orders_seen, moved)", """
WITH gone AS (
    DELETE FROM orders WHERE status = 'paid' RETURNING *
), saved AS (
    INSERT INTO archive SELECT * FROM gone
)
SELECT (SELECT count(*) FROM orders) AS orders_seen,
       (SELECT count(*) FROM gone) AS moved
""")#moves deleted rows into archive

show("5B after (orders, archive)",
     "SELECT (SELECT count(*) FROM orders), (SELECT count(*) FROM archive)")
#MATERIALIZED and NOT MATERIALIZED
cur.execute("""
CREATE TEMP TABLE big (id int PRIMARY KEY, note text);
INSERT INTO big SELECT g, 'order ' || g FROM generate_series(1, 500000) g;
ANALYZE big;
""")

for mode in ['MATERIALIZED',"NOT MATERIALIZED"]:
    show(f"6{mode}",f"""
EXPLAIN ANALYZE
WITH w as {mode} (SELECT * FROM big)
SELECT * FROM w WHERE id=3""")
conn.close()