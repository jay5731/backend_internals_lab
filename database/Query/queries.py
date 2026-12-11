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

def one(title,sql):
    print(f"\n---{title}")
    cur.execute(sql)
    for row in cur.fetchall():
        print(row)

cur.execute("""
    CREATE TEMP TABLE customers (id int PRIMARY KEY, name text);
    CREATE TEMP TABLE orders (id int PRIMARY KEY, customer_id int, status text, amount int);
    INSERT INTO customers VALUES (1,'Asha'), (2,'Ravi'), (3,'Meera');
    INSERT INTO orders VALUES
        (1,1,'paid',100), (2,1,'paid',300), (3,1,'refunded',50), (4,2,'paid',200);
""")
#ON VS WHERE
one("1a filter in ON","""
SELECT c.name,o.amount FROM customers c
LEFT JOIN orders o ON o.customer_id=c.id AND o.status='paid'
""")

one("1b filter in WHERE","""
SELECT c.name,o.amount FROM customers c
LEFT JOIN orders o ON o.customer_id=c.id
WHERE o.status='paid'""")
#Total amount the customer has spent 
one("2 subquery","""
SELECT c.name,t.total
FROM customers c 
JOIN (SELECT customer_id,sum(amount) AS total
FROM orders GROUP BY customer_id) AS t ON t.customer_id=c.id""")

one("3 top 2 per customer","""
SELECT c.name,x.amount
FROM customers c 
CROSS JOIN LATERAL(
SELECT amount FROM orders o
WHERE o.customer_id=c.id
ORDER BY amount DESC LIMIT 1) AS x""")


one("4 generate_series", """
    SELECT d::date
    FROM generate_series('2026-12-01'::date, '2026-12-05', '1 day') AS d
""")
#group by + having
one("5 where +having","""
SELECT customer_id,sum(amount) FROM orders
WHERE status='paid'
GROUP BY customer_id
HAVING sum(amount)>250
""")

one("6 rollup", """
    SELECT status, sum(amount) FROM orders
    GROUP BY ROLLUP (status)
    ORDER BY status
""")

#Window function
one("7 windoe","""
SELECT customer_id,amount,
sum(amount) OVER (PARTITION BY customer_id) AS customer_total
FROM orders
ORDER BY customer_id,amount""")

conn.close()