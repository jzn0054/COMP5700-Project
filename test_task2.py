import yaml
import task2


def write_yaml(path, data):
    with open(path, "w", encoding="utf-8") as file:
        yaml.dump(data, file)


def test_load_yaml_files(tmp_path):
    file1 = tmp_path / "file1.yaml"
    file2 = tmp_path / "file2.yaml"

    write_yaml(file1, {
        "element1": {
            "name": "audit logs",
            "requirements": ["req1"]
        }
    })

    write_yaml(file2, {
        "element1": {
            "name": "secrets",
            "requirements": ["req2"]
        }
    })

    yaml1, yaml2 = task2.load_yaml_files(file1, file2)

    assert yaml1["element1"]["name"] == "audit logs"
    assert yaml2["element1"]["name"] == "secrets"


def test_compare_kde_names(tmp_path):
    file1 = tmp_path / "cis-r1-kdes.yaml"
    file2 = tmp_path / "cis-r3-kdes.yaml"
    output = tmp_path / "name_differences.txt"

    write_yaml(file1, {
        "element1": {
            "name": "audit logs",
            "requirements": ["req1"]
        }
    })

    write_yaml(file2, {
        "element1": {
            "name": "secrets",
            "requirements": ["req2"]
        }
    })

    differences = task2.compare_kde_names(file1, file2, output)

    assert len(differences) == 2
    assert "audit logs" in output.read_text()
    assert "secrets" in output.read_text()


def test_compare_kde_names_and_requirements(tmp_path):
    file1 = tmp_path / "cis-r1-kdes.yaml"
    file2 = tmp_path / "cis-r3-kdes.yaml"
    output = tmp_path / "requirement_differences.txt"

    write_yaml(file1, {
        "element1": {
            "name": "audit logs",
            "requirements": ["req1"]
        }
    })

    write_yaml(file2, {
        "element1": {
            "name": "audit logs",
            "requirements": ["req1", "req2"]
        }
    })

    differences = task2.compare_kde_names_and_requirements(file1, file2, output)

    assert len(differences) == 1
    assert "req2" in output.read_text()