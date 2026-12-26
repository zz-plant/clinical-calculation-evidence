import json
from pathlib import Path

from cce.cli import main

ROOT = Path(__file__).resolve().parent.parent


def test_list_rules_json(capsys):
    code = main(["list-rules", "--json"])
    assert code == 0
    data = json.loads(capsys.readouterr().out)
    assert len(data) == 12


def test_show_rule(capsys):
    code = main(["show-rule", "bmi", "--json"])
    assert code == 0
    data = json.loads(capsys.readouterr().out)
    assert data["rule_id"] == "bmi"
    assert data["rule_digest"].startswith("sha256:")


def test_vectors_command(capsys):
    code = main(["vectors"])
    assert code == 0
    out = capsys.readouterr().out
    assert "status: pass" in out


def test_verify_command_exit_codes(tmp_path, capsys):
    case_path = tmp_path / "case.json"
    pass_path = tmp_path / "pass.json"
    fail_path = tmp_path / "fail.json"
    out_path = tmp_path / "record.json"
    case_path.write_text(
        json.dumps(
            {
                "schema_version": "cce/0.1",
                "case_id": "cli-1",
                "rule_id": "bmi",
                "inputs": [
                    {"name": "weight_kg", "value": "70", "unit": "kg"},
                    {"name": "height_cm", "value": "175", "unit": "cm"},
                ],
            }
        )
    )
    pass_path.write_text(
        json.dumps(
            {
                "schema_version": "cce/0.1",
                "candidate_id": "c1",
                "rule_id": "bmi",
                "outputs": [{"name": "bmi", "value": "22.9", "unit": "kg/m2"}],
            }
        )
    )
    fail_path.write_text(
        json.dumps(
            {
                "schema_version": "cce/0.1",
                "candidate_id": "c2",
                "rule_id": "bmi",
                "outputs": [{"name": "bmi", "value": "25.0", "unit": "kg/m2"}],
            }
        )
    )

    assert main(["verify", "--case", str(case_path), "--candidate", str(pass_path)]) == 0
    capsys.readouterr()

    assert main(["verify", "--case", str(case_path), "--candidate", str(fail_path), "--out", str(out_path)]) == 1
    record = json.loads(out_path.read_text())
    token = record["witness"]["replay_token"]

    # Replaying the failing token exits 1 and reports fail.
    assert main(["replay", token]) == 1
    replay_out = capsys.readouterr().out
    assert "status: fail" in replay_out

    # Provenance mapping works on the saved record.
    assert main(["provenance", "--record", str(out_path), "--format", "fhir", "--recorded", "2026-12-26T00:00:00Z"]) == 0
    fhir = json.loads(capsys.readouterr().out)
    assert fhir["resourceType"] == "Provenance"


def test_fuzz_command(capsys):
    assert main(["fuzz", "bmi", "--seed", "0", "--trials", "20"]) == 0
    assert "status: pass" in capsys.readouterr().out
