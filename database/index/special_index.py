from pg_common import connect,show_plan

conn=connect()
conn.autocommit=True
cur=conn.cursor()

#creating a table called accounts of people in different cities
#id is autofilled using serial
def make_accounts():
    cur.execute("DROP TABLE IF EXISTS accounts")
    cur.execute("""
        CREATE TABLE accounts(
        id serial PRIMARY KEY,
        email text,
        status text,
        city_id int,
        balance int
        )
"""
    )
    #200k rows.emails are mixed case,only 1 in 1000 is 'banned'
    cur.execute(
        """
INSERT INTO accounts(email,status,city_id,balance)
SELECT 'User'||g||'@Gmail.com', 
CASE WHEN g%1000=0 THEN 'banned' ELSE 'active' END,
(random()*999)::int,
(random()*10000)::int
FROM generate_series(1,200000)g
"""
    )
#prints the size of table with  partial index row
def size_of(index_name):
    cur.execute("SELECT pg_size_pretty(pg_relation_size(%s::regclass))",(index_name,))
    print(f" size of {index_name}:",cur.fetchone()[0])

make_accounts()

#---------EXPRESSION INDEX---------------
EMAIL_SQL="SELECT * FROM accounts WHERE lower(email)='user500@gmail.com'"

print("----1:no index-----")
show_plan(cur,EMAIL_SQL)

print("---1:plain index on email(won't help)")
cur.execute("CREATE INDEX idx_email on accounts(email)")
cur.execute("ANALYSE ACCOUNTS")
show_plan(cur,EMAIL_SQL)

print("--- 1: index on lower(email) ---")
cur.execute("DROP INDEX idx_email")
cur.execute("CREATE INDEX idx_email_lower ON accounts (lower(email))")
cur.execute("ANALYZE accounts")
show_plan(cur, EMAIL_SQL)

#PARTIAL INDEX
BANNED_SQL="SELECT * FROM accounts WHERE status='banned'"

print("------2:full index on status------")
cur.execute("CREATE INDEX idx_status_full on accounts(status)")
size_of("idx_status_full")
show_plan(cur,BANNED_SQL)

print("--- 2: partial index, only banned rows ---")
cur.execute("DROP INDEX idx_status_full")
cur.execute("CREATE INDEX idx_banned on accounts(status) where status='banned'")
cur.execute("ANALYSE accounts")
size_of('idx_banned')
show_plan(cur,BANNED_SQL)

print("--- 2: query for 'active' (partial index can't be used) ---")
show_plan(cur, "SELECT * FROM accounts WHERE status = 'active'")

#INDEX SCAN
BAL_SQL='SELECT balance FROM accounts WHERE city_id=5'

print("--- 3: normal index on city_id ---")
cur.execute("CREATE INDEX idx_city on accounts(city_id)")
cur.execute("VACUUM ANALYZE accounts")
show_plan(cur,BAL_SQL)

print("---3:index with balance INCLUDed")
cur.execute("DROP INDEX idx_city")
cur.execute("CREATE INDEX idx_city_cover on accounts(city_id) INCLUDE (balance)")
cur.execute("VACUUM ANALYZE ACCOUNTS")
show_plan(cur,BAL_SQL)

print("----3:same,with real run(heap)")
cur.execute("EXPLAIN (ANALYZE)" + BAL_SQL)
for row in cur.fetchall():
    print(" "+row[0])