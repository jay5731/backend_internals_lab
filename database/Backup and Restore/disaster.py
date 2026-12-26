#intentionally deleting a file
import time
from pathlib import Path
import psycopg2

conn = psycopg2.connect(host="localhost", port=5433,
                        user="postgres", dbname="postgres")
conn.autocommit = True
cur = conn.cursor()

cur.execute("INSERT INTO orders VALUES(3,'eraser')")
time.sleep(2)

cur.execute("SELECT now()")
good_time = str(cur.fetchone()[0])
Path(r"C:\pitr\target_time.txt").write_text(good_time)
print("good time:", good_time)
time.sleep(2)

cur.execute("DROP TABLE orders")
cur.execute("SELECT pg_switch_wal()")
conn.close()
print("orders is gone")

