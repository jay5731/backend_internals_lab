from pg_common import connect,make_orders_db,show_plan

AND_SQL = "SELECT * FROM orders WHERE user_id = 5 AND product_id = 7"
OR_SQL  = "SELECT * FROM orders WHERE user_id = 5 OR product_id = 7"

conn=connect()
cur=conn.cursor()
make_orders_db(cur)
#check whats happens without no index
print("--- STEP 1: no index, AND ---")
show_plan(cur, AND_SQL)

print("--- STEP 1: no index, OR ---")
show_plan(cur, OR_SQL)

#check what happens with one single index(AND =fast lookup,OR=slow lookup)
cur.execute("CREATE INDEX idx_both ON orders(user_id,product_id)")
cur.execute("ANALYZE orders")
print("--- STEP 2: multicolumn index, AND ---")
show_plan(cur, AND_SQL)

print("--- STEP 2: multicolumn index, OR ---")
show_plan(cur, OR_SQL)


cur.execute("DROP INDEX idx_both")#remove the multicolumn index first
cur.execute("CREATE INDEX idx_user ON orders (user_id)")
cur.execute("CREATE INDEX idx_product ON orders (product_id)")
cur.execute("ANALYZE orders")

print("--- STEP 3: combine index, AND ---")
show_plan(cur, AND_SQL)

print("--- STEP 3: combine index, OR ---")
show_plan(cur, OR_SQL)

