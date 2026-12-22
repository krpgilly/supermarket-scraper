from exports import exports


def test_write_matches_writes_report_to_module_directory(tmp_path, monkeypatch):
    monkeypatch.setattr(exports, "__file__", str(tmp_path / "exports.py"))
    matches = [
        (
            {
                "product": "Milk",
                "unit_value": 0.5,
                "unit_type": "100g",
                "raw_price": "£1.00",
                "raw_unit_price": "£1.00/100g",
            },
            {
                "product": "Whole Milk",
                "unit_value": 0.6,
                "unit_type": "100g",
                "raw_price": "£1.20",
                "raw_unit_price": "£1.20/100g",
            },
            82,
        ),
        (
            {
                "product": "Butter",
                "unit_value": 1.2,
                "unit_type": "100g",
                "raw_price": "£1.20",
                "raw_unit_price": "£1.20/100g",
            },
            {
                "product": "Salted Butter",
                "unit_value": 1.2,
                "unit_type": "100g",
                "raw_price": "£1.20",
                "raw_unit_price": "£1.20/100g",
            },
            91,
        ),
    ]

    rows = exports.matches_to_rows(matches)
    output = exports.write_matches(rows)

    assert output == tmp_path / "compared.txt"
    assert output.read_text(encoding="utf-8").splitlines()[-2:] == [
        "Milk | Whole Milk | 0.5 | 0.6 | tesco | 82.0",
        "Butter | Salted Butter | 1.2 | 1.2 | same | 91.0",
    ]
