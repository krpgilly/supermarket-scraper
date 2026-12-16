from exports import exports


def test_write_matches_writes_report_to_module_directory(tmp_path, monkeypatch):
    monkeypatch.setattr(exports, "__file__", str(tmp_path / "exports.py"))
    matches = [
        (
            {"product": "Milk", "unit_value": 0.5},
            {"product": "Whole Milk", "unit_value": 0.6},
            82,
        ),
        (
            {"product": "Butter", "unit_value": 1.2},
            {"product": "Salted Butter", "unit_value": 1.2},
            91,
        ),
    ]

    output = exports.write_matches(matches)

    assert output == tmp_path / "compared.txt"
    assert output.read_text(encoding="utf-8").splitlines()[-2:] == [
        "Milk | Whole Milk | 0.5 | 0.6 | Tesco | 82.0",
        "Butter | Salted Butter | 1.2 | 1.2 | same | 91.0",
    ]
