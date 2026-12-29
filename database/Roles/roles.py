import os

import psycopg2
from dotenv import load_dotenv

load_dotenv()
DB_URL = os.getenv("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/postgres")

def connect(**who):
    conn = psycopg2.connect(DB_URL, **who)  # who = log in as someone else
    conn.autocommit = True  # one error won't block the next query
    return conn


def run(conn, label, sql):
    try:
        with conn.cursor() as cur:
            cur.execute(sql)
            print(label, "->", cur.fetchall() if cur.description else "OK")
    except psycopg2.Error as e:
        print(label, "-> ERROR:", str(e).strip())

admin=connect()

run(admin,"drop table","DROP TABLE IF EXISTS roles_products")
run(admin,"drop role","DROP ROLE IF EXISTS shop_app")
run(admin, "table", "CREATE TABLE roles_products (id int, stock int)")
run(admin, "row", "INSERT INTO roles_products VALUES (1, 5)")
run(admin,"role","CREATE ROLE shop_app LOGIN PASSWORD 'eng123' CONNECTION LIMIT 2")


app=connect(user="shop_app",password="eng123")
#without role
run(app,"1 select","SELECT * FROM roles_products")

run(admin,"2 grant","GRANT SELECT ON roles_products TO shop_app")
#with role
run(app,"2a select","SELECT * FROM roles_products")
run(app,"2b update","UPDATE roles_products SET stock=0")

run(app,'3 create role',"CREATE ROLE hacker")

extra = []
for n in (2, 3):
    try:
        extra.append(connect(user="shop_app", password="eng123"))
        print("4 connection", n, "-> OK")
    except psycopg2.OperationalError as e:
        print("4 connection", n, "-> ERROR:", str(e).strip())
for conn in extra:
    conn.close()

run(admin,"timeout","ALTER ROLE shop_app SET statement_timeout='1s'")

run(app,"5 old session","SELECT pg_sleep(2)")

app.close()
app=connect(user='shop_app',password="eng123")
run(app,"6 new session","SELECT pg_sleep(2)")

run(app, "7 set", "SET statement_timeout = 0")
run(app, "7 sleep", "SELECT pg_sleep(2)")

app.close()
run(admin,"cleanup table","DROP TABLE roles_products")
run(admin,"cleanup role","DROP ROLE shop_app")
admin.close()