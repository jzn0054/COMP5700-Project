import os
import re
import json
import zipfile
import subprocess
import pandas as pd


TASK2_OUTPUT_DIR = "task2_outputs"
TASK3_OUTPUT_DIR = "task3_outputs"
PROJECT_YAMLS_ZIP = "project-yamls.zip"


def load_difference_files(name_diff_file, req_diff_file):
    with open(name_diff_file, "r", encoding="utf-8") as f:
        name_diffs = f.read().strip()

    with open(req_diff_file, "r", encoding="utf-8") as f:
        req_diffs = f.read().strip()

    return name_diffs, req_diffs


def map_differences_to_kubescape_controls(name_diffs, req_diffs, output_file):
    combined_text = (name_diffs + "\n" + req_diffs).lower()

    no_name_diff = "no differences in regards to element names" in combined_text
    no_req_diff = "no differences in regards to element requirements" in combined_text

    if no_name_diff and no_req_diff:
        with open(output_file, "w", encoding="utf-8") as f:
            f.write("NO DIFFERENCES FOUND")
        return []

    control_map = {
        "audit": "C-0034",
        "log": "C-0034",
        "privileged": "C-0057",
        "privilege": "C-0057",
        "secrets": "C-0012",
        "secret": "C-0012",
        "service account": "C-0035",
        "token": "C-0035",
        "network policy": "C-0260",
        "namespace": "C-0260",
        "host network": "C-0041",
        "host pid": "C-0041",
        "host ipc": "C-0041",
        "capabilities": "C-0055",
        "root": "C-0013",
        "read-only": "C-0017",
        "rbac": "C-0088",
        "cluster-admin": "C-0088",
        "wildcard": "C-0088",
        "container registry": "C-0078",
        "image": "C-0078",
    }

    matched_controls = set()

    for keyword, control in control_map.items():
        if keyword in combined_text:
            matched_controls.add(control)

    if not matched_controls:
        matched_controls.add("C-0000")

    controls = sorted(matched_controls)

    with open(output_file, "w", encoding="utf-8") as f:
        for control in controls:
            f.write(control + "\n")

    return controls


def prepare_project_yamls(project_zip):
    extracted_dir = os.path.join(TASK3_OUTPUT_DIR, "project_yamls")
    os.makedirs(extracted_dir, exist_ok=True)

    if project_zip.endswith(".zip"):
        if not os.path.exists(project_zip):
            raise FileNotFoundError(f"Could not find {project_zip}")

        with zipfile.ZipFile(project_zip, "r") as zip_ref:
            zip_ref.extractall(extracted_dir)

        return extracted_dir

    return project_zip


def empty_results_dataframe():
    return pd.DataFrame(columns=[
        "FilePath",
        "Severity",
        "Control name",
        "Failed resources",
        "All Resources",
        "Compliance score"
    ])


def run_kubescape(control_file, project_zip=PROJECT_YAMLS_ZIP):
    with open(control_file, "r", encoding="utf-8") as f:
        content = f.read().strip()

    os.makedirs(TASK3_OUTPUT_DIR, exist_ok=True)

    scan_target = prepare_project_yamls(project_zip)

    output_json = os.path.join(TASK3_OUTPUT_DIR, "kubescape_results.json")

    if content == "NO DIFFERENCES FOUND":
        command = [
            "kubescape",
            "scan",
            scan_target,
            "--format",
            "json",
            "--output",
            output_json
        ]
    else:
        controls = [line.strip() for line in content.splitlines() if line.strip()]

        command = [
            "kubescape",
            "scan",
            "control",
            ",".join(controls),
            scan_target,
            "--format",
            "json",
            "--output",
            output_json
        ]

    try:
        subprocess.run(command, check=True)
    except subprocess.CalledProcessError:
        print("Kubescape scan failed. Creating empty dataframe.")
        return empty_results_dataframe()

    if not os.path.exists(output_json):
        return empty_results_dataframe()

    return parse_kubescape_json(output_json)


def parse_kubescape_json(json_file):
    with open(json_file, "r", encoding="utf-8") as f:
        data = json.load(f)

    rows = []

    controls = data.get("summaryDetails", {}).get("controls", {})

    for control_id, control_data in controls.items():
        control_name = control_data.get("name", control_id)
        severity = control_data.get("severity", "UNKNOWN")
        failed = control_data.get("failedResources", 0)
        total = control_data.get("allResources", 0)
        score = control_data.get("complianceScore", 0)

        rows.append({
            "FilePath": json_file,
            "Severity": severity,
            "Control name": control_name,
            "Failed resources": failed,
            "All Resources": total,
            "Compliance score": score
        })

    return pd.DataFrame(rows)


def generate_csv(scan_dataframe, csv_file):
    os.makedirs(os.path.dirname(csv_file), exist_ok=True)

    columns = [
        "FilePath",
        "Severity",
        "Control name",
        "Failed resources",
        "All Resources",
        "Compliance score"
    ]

    if scan_dataframe.empty:
        scan_dataframe = empty_results_dataframe()

    scan_dataframe.to_csv(csv_file, index=False, columns=columns)

    return csv_file


def run_task3():
    os.makedirs(TASK3_OUTPUT_DIR, exist_ok=True)

    task2_files = os.listdir(TASK2_OUTPUT_DIR)

    name_files = [
        file for file in task2_files
        if file.endswith("_element_name_differences.txt")
    ]

    for name_file in name_files:
        pair_name = name_file.replace("_element_name_differences.txt", "")

        req_file = f"{pair_name}_element_requirement_differences.txt"

        name_path = os.path.join(TASK2_OUTPUT_DIR, name_file)
        req_path = os.path.join(TASK2_OUTPUT_DIR, req_file)

        if not os.path.exists(req_path):
            continue

        control_file = os.path.join(
            TASK3_OUTPUT_DIR,
            f"{pair_name}_kubescape_controls.txt"
        )

        csv_file = os.path.join(
            TASK3_OUTPUT_DIR,
            f"{pair_name}_kubescape_results.csv"
        )

        name_diffs, req_diffs = load_difference_files(name_path, req_path)

        map_differences_to_kubescape_controls(
            name_diffs,
            req_diffs,
            control_file
        )

        df = run_kubescape(control_file, PROJECT_YAMLS_ZIP)

        generate_csv(df, csv_file)

        print(f"Saved {csv_file}")


if __name__ == "__main__":
    run_task3()