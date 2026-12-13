
#Running select,distinct,order by ,union and intersect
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

def q(label, sql):
    """Run a SELECT, print the rows, return them. Just saves repeating 3 lines."""
    cur.execute(sql)
    rows = cur.fetchall()
    print(f"{label}: {rows}")
    return rows

cur.execute("CREATE TEMP TABLE customers (id int PRIMARY KEY, name text)")
cur.execute("""
    CREATE TEMP TABLE orders (
        id          int PRIMARY KEY,
        customer_id int,
        status      text,
        amount      numeric,
        created_at  date,
        coupon      text          -- NULL when no coupon used
    )
""")

cur.executemany("INSERT INTO customers VALUES (%s, %s)",
                [(1, "Asha"), (2, "Ravi"), (3, "Meena")])
cur.executemany("INSERT INTO orders VALUES (%s, %s, %s, %s, %s, %s)", [
    (1, 1, "paid",     100, "2026-01-05", "DIWALI"),
    (2, 1, "paid",     200, "2026-01-10", None),
    (3, 2, "refunded",  50, "2026-01-10", None),
    (4, 2, "paid",     300, "2026-01-12", "NEW10"),
    (5, 3, "paid",     100, "2026-01-12", None),
    (6, 1, "pending",   80, "2026-01-15", None),
    (7, 3, "paid",     100, "2026-01-15", "NEW10"),
])

print("/n----PART 1:Select Lists-----")

q("1A","SELECT status FROM orders")
q("1B","SELECT DISTINCT status FROM orders")
q("1C","SELECT DISTINCT customer_id,status FROM orders")

cur.execute("SELECT id, amount * 1.18 AS amount_with_gst FROM orders WHERE id = 1")
print("1D label:", [d[0] for d in cur.description], cur.fetchall())

q("1E","""
SELECT DISTINCT ON (customer_id) customer_id,id,created_at
FROM orders
ORDER BY customer_id,created_at DESC,id DESC""")
#Order by doesnt have customer_id
try:
    cur.execute("""
        SELECT DISTINCT ON (customer_id) customer_id, id
        FROM orders
        ORDER BY created_at DESC
    """)
except psycopg2.Error as e:
    print("1F error:", e.pgerror.splitlines()[0])


print("/n---PART 2:Combining queries----")
paid="SELECT customer_id FROM orders WHERE status='paid'"
coupon="SELECT customer_id FROM orders WHERE coupon IS NOT NULL"
q("2A", f"{paid} UNION {coupon}")
q("2B", f"{paid} UNION ALL {coupon}")
q("2C",f"{paid} INTERSECT {coupon}")
q("2C","SELECT id FROM customers EXCEPT SELECT customer_id FROM orders WHERE status='pending'")

print("\n---PART 3:Sorting---")
q("3A", "SELECT id, coupon FROM orders ORDER BY coupon")
q("3B", "SELECT id, coupon FROM orders ORDER BY coupon NULLS FIRST")

#pagination
#a function that acts like as if we are clicking a new page
def page(order_by, n):
    cur.execute(f"SELECT id FROM orders ORDER BY {order_by} LIMIT 3 OFFSET {n * 3}")
    return [r[0] for r in cur.fetchall()]

#With ID
pages = [page("created_at DESC, id DESC", n) for n in range(3)]
print("3C pages:", pages)
flat = [i for p in pages for i in p]
print("3C all ids once each?", sorted(flat) == [1, 2, 3, 4, 5, 6, 7])
#Without ID
pages_bad = [page("created_at DESC", n) for n in range(3)]
print("3D pages (no tiebreaker):", pages_bad)

cur.close()
conn.close()