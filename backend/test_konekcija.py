import oracledb
from dotenv import load_dotenv
import os

load_dotenv()

user = os.environ["DB_USER"]
password = os.environ["DB_PASSWORD"]
dsn = os.environ["DB_DSN"]

con = oracledb.connect(user=user, password=password, dsn=dsn)
print(f"Konekcija uspesna: Oracle {con.version}")

with con.cursor() as cur:
    cur.execute("""
        SELECT object_type, COUNT(*) AS broj
          FROM user_objects
         WHERE object_type IN ('TABLE', 'VIEW', 'TRIGGER', 'PROCEDURE',
                               'PACKAGE', 'INDEX', 'TYPE')
         GROUP BY object_type
         ORDER BY object_type
    """)
    rows = cur.fetchall()

print("\n{:<12} {:>6}".format("Tip", "Broj"))
print("-" * 20)
for obj_type, count in rows:
    print(f"{obj_type:<12} {count:>6}")

con.close()
