import json
import pandas as pd
import task3


def test_load_difference_files(tmp_path):
    name_file = tmp_path / "name_diffs.txt"
    req_file = tmp_path / "req_diffs.txt"

    name_file.write_text("audit logs,ABSENT-IN-a,PRESENT-IN-b,NA", encoding="utf-8")
    req_file.write_text("secrets,ABSENT-IN-a,PRESENT-IN-b,req1", encoding="utf-8")

    name_diffs, req_diffs = task3.load_difference_files(name_file, req_file)

    assert "audit logs" in name_diffs
    assert "secrets" in req_diffs


def test_map_differences_to_kubescape_controls(tmp_path):
    output_file = tmp_path / "controls.txt"

    controls = task3.map_differences_to_kubescape_controls(
        "audit logs are different",
        "secrets are different",
        output_file
    )

    assert "C-0034" in controls
    assert "C-0012" in controls
    assert "C-0034" in output_file.read_text(encoding="utf-8")


def test_run_kubescape(monkeypatch, tmp_path):
    control_file = tmp_path / "controls.txt"
    control_file.write_text("NO DIFFERENCES FOUND", encoding="utf-8")

    monkeypatch.setattr(task3, "prepare_project_yamls", lambda project_zip: "fake_project_folder")
    monkeypatch.setattr(task3.subprocess, "run", lambda command, check: None)
    monkeypatch.setattr(task3, "parse_kubescape_json", lambda json_file: pd.DataFrame([
        {
            "FilePath": "fake.json",
            "Severity": "High",
            "Control name": "Test Control",
            "Failed resources": 1,
            "All Resources": 2,
            "Compliance score": 50
        }
    ]))

    df = task3.run_kubescape(control_file, "fake.zip")

    assert not df.empty
    assert df.iloc[0]["Control name"] == "Test Control"


def test_generate_csv(tmp_path):
    csv_file = tmp_path / "results.csv"

    df = pd.DataFrame([
        {
            "FilePath": "file.yaml",
            "Severity": "High",
            "Control name": "Test Control",
            "Failed resources": 1,
            "All Resources": 2,
            "Compliance score": 50
        }
    ])

    task3.generate_csv(df, csv_file)

    content = csv_file.read_text(encoding="utf-8")

    assert csv_file.exists()
    assert "FilePath,Severity,Control name,Failed resources,All Resources,Compliance score" in content
    assert "Test Control" in content