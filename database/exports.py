from pathlib import Path


def matches_to_rows(matches):
    rows = []
    for t, s, score in matches:
        if t["unit_value"] == s["unit_value"]:
            cheaper = "same"
        elif t["unit_value"] < s["unit_value"]:
            cheaper = "tesco"
        else:
            cheaper = "sainsburys"

        rows.append(
            {
                "unit_type": t["unit_type"],
                "tesco_product": t["product"],
                "tesco_unit_value": float(t["unit_value"]),
                "sainsburys_product": s["product"],
                "sainsburys_unit_value": float(s["unit_value"]),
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
