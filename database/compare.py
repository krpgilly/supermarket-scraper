import pandas as pd
import sqlite3
from rapidfuzz import process, fuzz
from exports.exports import matches_to_rows, write_csv, write_matches
from exports.build_json import write_json
import re

VARIANT_WORDS = [
    "skimmed",
    "semi",
    "whole",
    "uht",
    "longlife",
    "filtered",
    "extra",
    "mature",
    "mild",
    "medium",
    "large",
    "finest",
    "organic",
    "grated",
    "slices",
    "salted",
    "unsalted",
    "greek",
]


def load_latest():
    conn = sqlite3.connect("products.db")
    df = pd.read_sql_query(
        """SELECT pr.id, s.name AS store, p.name AS product,
               pr.unit_value, pr.unit_type, pr.raw_price, pr.raw_unit_price
        FROM prices pr
        JOIN products p ON pr.product_id = p.id
        JOIN stores s ON pr.store_id = s.id
""",
        conn,
    )

    conn.close()
    return df.sort_values("id").groupby(["store", "product"]).tail(1)


def clean(name):
    n = name.lower()
    for w in ["sainsbury's", "stamford street co.", "tesco", "british"]:
        n = n.replace(w, "")
    n = re.sub(r"\d+(\.\d+)?\s*(g|kg|ml|l|litre|pack|pints?)\b", "", n)
    return " ".join(n.split())


def categorise(name):
    n = name.lower()

    if re.search(r"\bcheddar\b", n):
        if re.search(r"\bextra\s+mature\b", n):
            return "extra mature cheddar"
        if re.search(r"\bmature\b", n):
            return "mature cheddar"
        return "cheddar"

    if re.search(r"\bbutter\b", n):
        if re.search(r"\bsalted\b", n):
            return "salted butter"
        if re.search(r"\bunsalted\b", n):
            return "unsalted butter"
        return "butter"

    return None


def pack_size(name):
    n = name.lower()
    m = re.search(r"\bx\s*(\d+)\b|\b(\d+)\s*(?:pack|x)\b", n)
    if not m:
        return None
    return int(m.group(1) or m.group(2))


def variants(name):
    n = name.lower().replace("-", " ")
    return {w for w in VARIANT_WORDS if w in n.split()}


def match_products():
    df = load_latest()
    df["clean"] = df["product"].apply(clean)
    df["variants"] = df["product"].apply(variants)

    tesco = df[df["store"] == "Tesco"]
    sains = df[df["store"] == "Sainsburys"]

    matches = []

    for _, t in tesco.iterrows():
        pool = sains[sains["unit_type"] == t["unit_type"]]
        if t["unit_type"] == "each":
            size = pack_size(t["product"])
            pool = pool[pool["product"].apply(pack_size) == size]
        pool = pool[
            pool["product"].apply(lambda p: variants(p) == variants(t["product"]))
        ]
        if pool.empty:
            continue
        match = process.extractOne(
            t["clean"],
            pool["clean"].tolist(),
            scorer=fuzz.token_sort_ratio,
            score_cutoff=70,
        )
        if match:
            s = pool.iloc[match[2]]
            matches.append((t, s, match[1]))

    best = {}
    for t, s, score in matches:
        key = s["product"]
        if key not in best or score > best[key][2]:
            best[key] = (t, s, score)
    matches = list(best.values())

    return matches


if __name__ == "__main__":
    matches = match_products()
    rows = matches_to_rows(matches)
    write_matches(rows)
    write_csv(rows)
    write_json(rows)
    print(f"Wrote {len(rows)} comparisons")
