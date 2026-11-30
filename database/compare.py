from pathlib import Path
import pandas as pd
import sqlite3
from rapidfuzz import process, fuzz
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
               pr.unit_value, pr.unit_type, pr.raw_price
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


def write_matches(matches):
    output = Path(__file__).parent / "compared.txt"
    with output.open("w", encoding="utf-8") as file:
        file.write(
            "Closest product candidates (fuzzy matches; not manually verified)\n"
        )
        file.write(
            "Tesco product | Sainsbury's candidate | Tesco unit | Sainsbury's unit | cheaper | match quality score (/100)\n"
        )
        for t, s, score in matches:
            if t["unit_value"] == s["unit_value"]:
                cheaper = "same"
            elif t["unit_value"] < s["unit_value"]:
                cheaper = "Tesco"
            else:
                cheaper = "Sainsburys"
            file.write(
                f"{t['product']} | {s['product']} | "
                f"{t['unit_value']} | {s['unit_value']} | {cheaper} | "
                f"{score:.1f}\n"
            )
    return output


if __name__ == "__main__":
    matches = match_products()
    output = write_matches(matches)
    print(f"Wrote {len(matches)} product candidates to {output}")
