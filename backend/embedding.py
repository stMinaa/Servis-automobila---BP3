"""
Ucitavanje embedding modela i pravljenje vektora za 4b.
Model se ucitava jednom pri pokretanju aplikacije.
"""
import array
from sentence_transformers import SentenceTransformer

MODEL_IME = "intfloat/multilingual-e5-small"

model = SentenceTransformer(MODEL_IME)


def napravi_vektor(tekst):
    """
    Vraca array.array('f', ...) spreman za bind u oracledb VECTOR kolonu.
    Koristi prefiks 'query: ' i normalizaciju, kao sto su napravljeni
    embeddinzi u bazi.
    """
    embedding = model.encode(
        tekst,
        normalize_embeddings=True,
    )
    return array.array("f", embedding)
