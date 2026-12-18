#Writing sub details inside columns ,jsonb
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

def run(title, sql):
    print(f"\n--- {title} ---")
    if not sql.strip():
        print("(not written yet)")
        return
    cur.execute(sql)
    if cur.description:          # only SELECT / RETURNING give rows back
        for row in cur.fetchall():
            print(row)
    else:
        print("done")

cur.execute("""
CREATE TEMP TABLE products (
id int PRIMARY KEY,
name text NOT NULL,
details jsonb NOT NULL);
INSERT INTO products VALUES
    (1, 'Phone',  '{"brand": "Acme", "price": 15000, "tags": ["mobile", "5g"], "specs": {"ram": 8}}'),
    (2, 'Laptop', '{"brand": "Zen",  "price": 55000, "tags": ["work"], "specs": {"ram": 16}}'),
    (3, 'Tablet', '{"brand": "Acme", "price": 22000, "tags": ["mobile"], "specs": {"ram": 6}, "discount": 10}'),
    (4, 'Watch',  '{"brand": "Zen",  "price": 5000,  "tags": [], "specs": {}}');""")

run("1 brand","""SELECT details->'brand' FROM products""")
run("2 ram",""" SELECT details->'specs'->>'ram' FROM products""")
run("3 price filter",""" SELECT name FROM products WHERE (details->>'price')::integer>10000""")
run("4 contains brand","""SELECT * FROM products WHERE details @> '{"tags":["mobile"]}'""")
run("5 has a key","""SELECT * FROM products WHERE details ? 'discount'""")

cur.execute("SET enable_seqscan=off")

run("6 gin index","""CREATE index gin_product_index ON products USING GIN(details)""")
run("7 explain","""EXPLAIN SELECT * FROM products WHERE details @> '{"tags":["mobile"]}'""")
run("8 change",""" UPDATE products SET details=jsonb_set(details,'{price}','"14000"') WHERE id=1 RETURNING*""")
conn.close()