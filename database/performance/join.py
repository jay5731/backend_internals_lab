import psycopg2

import os
from dotenv import load_dotenv
load_dotenv()
DB_URL = os.getenv("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/postgres")
conn=psycopg2.connect(DB_URL)
conn.autocommit=True
cur=conn.cursor()

def show(sql):
    cur.execute(sql)
    return cur.fetchall() if cur.description else []

def plan(title,sql):
    print(f"\n==={title}===")
    for (line,) in show("EXPLAIN (ANALYZE,COSTS OFF,TIMING OFF)" +sql):
        print(line)

def setup():
    show("DROP TABLE IF EXISTS jx_items,jx_orders,jx_customers")
    show("CREATE TABLE jx_customers (id int PRIMARY KEY,city text)")
    show("INSERT INTO jx_customers SELECT g,'city_' || (g%200) FROM generate_series(1,2000)g")
    show("CREATE TABLE jx_orders(id int PRIMARY KEY,customer_id int)")
    show("INSERT INTO jx_orders SELECT g,(random()*1999)::int+1 FROM generate_series(1,100000)g")
    show("CREATE INDEX on jx_orders (customer_id)")
    show("CREATE TABLE jx_items (id int PRIMARY KEY, order_id int)")
    show("INSERT INTO jx_items SELECT g, (random()*99999)::int + 1 FROM generate_series(1, 500000) g")
    show("CREATE INDEX ON jx_items (order_id)")


    show("ANALYZE jx_customers,jx_orders,jx_items")
#from items->orders->customers(big tables then filter)
#items belong to which order and orders belong to which customer
BAD_ORDER="""
SELECT count(*) FROM jx_items i
JOIN jx_orders o ON i.order_id=o.id
JOIN jx_customers c ON o.customer_id=c.id
WHERE c.city='city_5'
"""

#customer->order->items(filter first)
GOOD_ORDER="""
SELECT count(*) FROM jx_customers c
JOIN jx_orders o ON o.customer_id=c.id
JOIN jx_items i on i.order_id=o.id
WHERE c.city='city_5'
"""

COMMA="""
SELECT count(*) FROM jx_items i,jx_orders o,jx_customers c
WHERE i.order_id=o.id and o.customer_id=c.id AND c.city='city_5'"""


SUBQ="""
SELECT count(*) FROM jx_customers c,
(SELECT o.customer_id 
FROM jx_orders o
JOIN jx_items i ON i.order_id=o.id) ss 
WHERE ss.customer_id=c.id AND c.city='city_5'"""
if __name__=="__main__":
    setup()

    for name in ("join_collapse_limit","from_collapse_limit","geqo_threshold"):
        print(name,"=",show(f"SHOW {name}")[0][0])
#planner is free,it should ignore the written order
    plan("1,DEFAULT,BAD_ORDER written",BAD_ORDER)
#forcing the planner to follow the written order
    show("SET join_collapse_limit=1")
    plan("2.join_collapse_limit=1,BAD ORDER written",BAD_ORDER)
#forced mode with a good order
    plan("3.join_collapse_limit=1",GOOD_ORDER)

    show("RESET join_collapse_limit")
    plan("4.DEFAULT,comma style(compare with 1)",COMMA)

    plan("5.DEFAULT,SUBQ",SUBQ)

    show("SET from_collapse_limit=1")
    plan("6.from_collapse_limit-1,SUBQ",SUBQ)
    show("RESET from_collapse_limit")