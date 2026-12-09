"""
Jednokratno popunjavanje kolone Embedding za sve RadniNalog sa Embedding IS NULL.
Pokreni: cd backend && .venv\Scripts\python skripte\popuni_embeddinge.py

Koristi isti model i normalizaciju kao aplikacija (backend/embedding.py).
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import oracledb
from embedding import napravi_vektor

conn = oracledb.connect(user="servis", password="Servis2026",
                        dsn="localhost:1521/FREEPDB1")
cur = conn.cursor()

cur.execute("""
    SELECT DISTINCT OpisNeispravnosti
    FROM RadniNalog
    WHERE Embedding IS NULL AND OpisNeispravnosti IS NOT NULL
""")
opisi = [red[0] for red in cur]
print(f"Razlicitih opisa sa Embedding IS NULL: {len(opisi)}")

for i, opis in enumerate(opisi, 1):
    v = napravi_vektor(opis)
    cur.execute("""
        UPDATE RadniNalog
        SET Embedding = :v
        WHERE OpisNeispravnosti = :o AND Embedding IS NULL
    """, v=v, o=opis)
    if i % 10 == 0:
        print(f"  {i}/{len(opisi)} opisa obradjeno...")

conn.commit()
print("Gotovo.")
conn.close()
