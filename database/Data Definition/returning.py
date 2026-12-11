#A command that helps to get the exact data stored in query we created or changed instead of a seperate UPDATE/INSERT/DELETE and SELECT command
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

def run(sql, params=None):
    """Run one statement. Returns the rows RETURNING gave back ([] if none)."""
    cur.execute(sql, params)
    return cur.fetchall() if cur.description else []

def show(title,rows):
    print(f"{title}:{rows}")

run("DROP TABLE IF EXISTS ret_products")
run("DROP FUNCTION IF EXISTS ret_upper_name() CASCADE")
run("""
    CREATE TABLE ret_products (
        id    serial PRIMARY KEY,
        name  text UNIQUE,
        price numeric(10,2)
    )
""")
rows = run("""
    INSERT INTO ret_products (name, price)
    VALUES ('pen', 10), ('book', 50)
    RETURNING id
""")
show("1a multi-row insert ids", rows)

rows = run("INSERT INTO ret_products (name, price) VALUES ('bag', 80) RETURNING id")
show("1b single insert id", rows)

rows=run("""
UPDATE ret_products
SET price=round(price*1.10,2)
WHERE price<=50
RETURNING name,price AS new_price""")
show("2 update returning",rows)

rows = run("DELETE FROM ret_products WHERE name = 'bag' RETURNING *")
show("3a delete 'bag'", rows)

rows = run("DELETE FROM ret_products WHERE name = 'bag' RETURNING *")
show("3b delete 'bag' again", rows)
if not rows:
    print(" -> empty=nothing was deleted")

#this are for PG 18 onwards (old and new)
try:
    rows = run("""
        UPDATE ret_products
        SET price = price + 5
        WHERE name = 'pen'
        RETURNING name, old.price AS old_price, new.price AS new_price
    """)
    show("4 old/new on update", rows)
except psycopg2.Error as e:
    print("4 skipped (needs PG 18):", str(e).strip().splitlines()[0])

try:
    rows=run("""
INSERT INTO ret_products (name,price)
VALUES ('pen',99),('cup',20)
ON CONFLICT (name) DO UPDATE SET price=EXCLUDED.price
RETURNING name,old.price AS old_price, new.price AS new_price""")
    show("5 upsert old/new",rows)
except psycopg2.Error as e:
    print("5 skipped (needs PG 18):", str(e).strip().splitlines()[0])

run("""
CREATE FUNCTION ret_upper_name() RETURNS trigger AS $$
BEGIN
NEW.name:=upper(NEW.name);
RETURN NEW;
END;
$$ LANGUAGE plpgsql""")
run("""CREATE TRIGGER ret_upper BEFORE INSERT OR UPDATE ON ret_products
FOR EACH ROW EXECUTE FUNCTION ret_upper_name()""")

rows = run("INSERT INTO ret_products (name, price) VALUES ('mug', 7) RETURNING id, name")
show("6 insert 'mug' with trigger", rows)

show('final table',run('SELECT * FROM ret_products ORDER BY id'))

cur.close()
conn.close()