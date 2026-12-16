from pathlib import Path
import csv


def matches_to_rows(matches):
    rows = []
    for t, s, score in matches:
        if t["unit_value"] == s["unit_value"]:
            cheaper = "same"
        elif t["unit_value"] < s["unit_value"]:
            cheaper = "tesco"
        else:
            cheaper = "sainsburys"

        diff = round(float(t["unit_value"]) - float(s["unit_value"]), 3)
        pct = round(diff / float(s["unit_value"]) * 100, 1) if s["unit_value"] else None

        rows.append(
            {
                "unit_type": t["unit_type"],
                "tesco_product": t["product"],
                "tesco_price": t["raw_price"],
                "tesco_raw_unit_price": t["raw_unit_price"],
                "tesco_unit_value": float(t["unit_value"]),
                "sainsburys_product": s["product"],
                "sainsburys_price": s["raw_price"],
                "sainsburys_raw_unit_price": s["raw_unit_price"],
                "sainsburys_unit_value": float(s["unit_value"]),
                "difference": diff,
                "difference_pct": pct,
                "cheaper": cheaper,
                "match_score": float(score),
            }
        )
    return rows


def write_matches(rows):
    output = Path(__file__).parent / "compared.txt"
    with output.open("w", encoding="utf-8") as file:
        file.write(
            "Closest product candidates (fuzzy matches; not manually verified)\n"
        )
        file.write(
            "Tesco product | Sainsbury's candidate | Tesco unit | Sainsbury's unit | cheaper | match quality score (/100)\n"
        )
        for r in rows:
            file.write(
                f"{r['tesco_product']} | {r['sainsburys_product']} | "
                f"{r['tesco_unit_value']} | {r['sainsburys_unit_value']} | "
                f"{r['cheaper']} | {r['match_score']:.1f}\n"
            )

    return output


def write_csv(rows):
    output = Path(__file__).parent / "comparison.csv"
    with output.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    return output
