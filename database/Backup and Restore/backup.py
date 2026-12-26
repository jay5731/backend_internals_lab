#backup and restore
import subprocess

def run(*cmd):
    subprocess.run(cmd,check=True)

def sql(db, query):
    run("psql", "-U", "postgres", "-X", "-d", db, "-c", query)
#delete things that are existing
run("dropdb","-U","postgres","--if-exists","practice")
run("dropdb","-U","postgres","--if-exists","restore")
run("createdb", "-U", "postgres", "practice")
sql("practice", "CREATE TABLE products (name text, price int); INSERT INTO products VALUES ('pen',10), ('book',200)")
#dump
run("pg_dump","-U","postgres","-d","practice","-f","backup.sql")

sql("practice","INSERT INTO products VALUES('eraser',5)")

run("createdb","-U",'postgres',"-T","template0","restore")
run("psql","-U","postgres","-X","-v","ON_ERROR_STOP=on","-d","restore","-f","backup.sql")

print("\nORIGINAL")
sql("practice", "SELECT * FROM products")
print("\nRESTORED")
sql("restore", "SELECT * FROM products")

#delete a table
run("pg_dump", "-U", "postgres", "-Fc", "-d", "practice", "-f", "shop.dump")
sql("practice", "DROP TABLE products")
run("pg_restore","-U","postgres","-d","practice","-t","products","shop.dump")
print("\nPART 1")
sql("practice", "SELECT * FROM products")

#Restore a database that is not empty
run("dropdb", "-U", "postgres", "--if-exists", " restore")
run("createdb","-U","postgres","-T",'template0'," restore")
load=['psql','-U','postgres','-X','-d',' restore','-f','backup.sql']
run(*load)#unpacks list into separate values
run(*load)
print("\nPART 2A: no safety")
sql("restore", "SELECT * FROM products")
#Safety net
run(*load, "-v", "ON_ERROR_STOP=on", "--single-transaction", check=False)
print("\nPART 3: with safety")
sql("restore", "SELECT * FROM products")