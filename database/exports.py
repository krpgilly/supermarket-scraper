from pathlib import Path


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
