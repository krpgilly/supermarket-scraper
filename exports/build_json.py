import json
from datetime import datetime
from pathlib import Path


def build_payload(rows):
    summary = {"tesco": 0, "sainsburys": 0, "same": 0}
    comparisons = []

    for r in rows:
        summary[r["cheaper"]] += 1
        comparisons.append(
            {
                "unit_type": r["unit_type"],
                "tesco": {
                    "product": r["tesco_product"],
                    "price": r["tesco_price"],
                    "raw_unit_price": r["tesco_raw_unit_price"],
                    "unit_value": r["tesco_unit_value"],
                },
                "sainsburys": {
                    "product": r["sainsburys_product"],
                    "price": r["sainsburys_price"],
                    "raw_unit_price": r["sainsburys_raw_unit_price"],
                    "unit_value": r["sainsburys_unit_value"],
                },
                "difference": r["difference"],
                "difference_pct": r["difference_pct"],
                "cheaper": r["cheaper"],
                "match_score": round(r["match_score"], 1),
            }
        )

    return {
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "count": len(rows),
        "note": (
            "Fuzzy matched, not manually verified. Unit prices can vary with "
            "pack size. difference = Tesco minus Sainsburys per unit (positive "
            "means Tesco costs more). Summary covers matched products only."
        ),
        "summary": summary,
        "comparisons": comparisons,
    }


def write_json(rows):
    output = Path(__file__).parent / "comparison.json"
    with output.open("w", encoding="utf-8") as f:
        json.dump(build_payload(rows), f, indent=2, ensure_ascii=False)
    return output
