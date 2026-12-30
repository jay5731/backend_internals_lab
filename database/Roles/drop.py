import os

import psycopg2
from dotenv import load_dotenv

load_dotenv()
DB_URL = os.getenv("DATABASE_URL", "postgresql://postgres:YOUR_PASSWORD@localhost:5432/YOUR_DB")

conn = psycopg2.connect(DB_URL)  # must be a superuser
conn.autocommit = True           # one failed statement won't block the next
cur = conn.cursor()

def run(sql):
    """Run one statement, print the rows or the error, keep going."""
    print(f"\n> {sql}")
    try:
        cur.execute(sql)
        print(cur.fetchall() if cur.description else "OK")
    except psycopg2.Error as e:
        print(e.pgerror.strip())

run("DROP TABLE IF EXISTS r_orders")
run("DROP ROLE IF EXISTS r_app")
run("DROP ROLE IF EXISTS r_readers")
run("CREATE TABLE r_orders (id int, item text)")
run("INSERT INTO r_orders VALUES (1, 'pen')")

# 1. group role
run("CREATE ROLE r_readers NOLOGIN")
run("GRANT SELECT ON r_orders TO r_readers")

# 2. login role, then add it to the group
run("CREATE ROLE r_app LOGIN")
run("GRANT r_readers TO r_app")          

# 3. act as r_app
run("SET ROLE r_app")
run("SELECT * FROM r_orders")            
run("INSERT INTO r_orders VALUES (2, 'notebook')")  
run("RESET ROLE")

# 4. drop the group
run("DROP ROLE r_readers")              

# 5. make r_app the owner, then drop it
run("ALTER TABLE r_orders OWNER TO r_app")
run("DROP ROLE r_app")                   

# 6. remove r_app, keep the table
run("REASSIGN OWNED BY r_app TO CURRENT_USER")
run("DROP OWNED BY r_app")
run("DROP ROLE r_app")
run("SELECT * FROM r_orders")            

# 7. now the group
run("DROP OWNED BY r_readers")           
run("DROP ROLE r_readers")

conn.close()