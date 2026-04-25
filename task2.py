import os
import yaml
from collections import defaultdict


OUTPUT_DIR = "outputs3"
COMPARATOR_OUTPUT_DIR = "task2_outputs"


def load_yaml_files(file1, file2):
    with open(file1, "r", encoding="utf-8") as f:
        yaml1 = yaml.safe_load(f)

    with open(file2, "r", encoding="utf-8") as f:
        yaml2 = yaml.safe_load(f)

    if not isinstance(yaml1, dict):
        raise ValueError(f"{file1} is not a valid YAML dictionary")

    if not isinstance(yaml2, dict):
        raise ValueError(f"{file2} is not a valid YAML dictionary")

    return yaml1, yaml2


def get_kde_map(yaml_data):
    kde_map = {}

    for element in yaml_data.values():
        if not isinstance(element, dict):
            continue

        name = str(element.get("name", "")).strip()
        requirements = element.get("requirements", [])

        if not name:
            continue

        if not isinstance(requirements, list):
            requirements = [str(requirements)]

        key = name.lower()

        kde_map[key] = {
            "name": name,
            "requirements": [str(req).strip() for req in requirements]
        }

    return kde_map


def compare_kde_names(yaml_file1, yaml_file2, output_file):
    yaml1, yaml2 = load_yaml_files(yaml_file1, yaml_file2)

    kde1 = get_kde_map(yaml1)
    kde2 = get_kde_map(yaml2)

    names1 = set(kde1.keys())
    names2 = set(kde2.keys())

    differences = []

    file1_name = os.path.basename(yaml_file1)
    file2_name = os.path.basename(yaml_file2)

    for name in sorted(names1 - names2):
        differences.append(
            f"{kde1[name]['name']},ABSENT-IN-{file2_name},PRESENT-IN-{file1_name}"
        )

    for name in sorted(names2 - names1):
        differences.append(
            f"{kde2[name]['name']},ABSENT-IN-{file1_name},PRESENT-IN-{file2_name}"
        )

    with open(output_file, "w", encoding="utf-8") as f:
        if differences:
            f.write("\n".join(differences))
        else:
            f.write("NO DIFFERENCES IN REGARDS TO ELEMENT NAMES")

    return differences


def compare_kde_names_and_requirements(yaml_file1, yaml_file2, output_file):
    yaml1, yaml2 = load_yaml_files(yaml_file1, yaml_file2)

    kde1 = get_kde_map(yaml1)
    kde2 = get_kde_map(yaml2)

    names1 = set(kde1.keys())
    names2 = set(kde2.keys())

    differences = []

    file1_name = os.path.basename(yaml_file1)
    file2_name = os.path.basename(yaml_file2)

    for name in sorted(names1 - names2):
        differences.append(
            f"{kde1[name]['name']},ABSENT-IN-{file2_name},PRESENT-IN-{file1_name},NA"
        )

    for name in sorted(names2 - names1):
        differences.append(
            f"{kde2[name]['name']},ABSENT-IN-{file1_name},PRESENT-IN-{file2_name},NA"
        )

    for name in sorted(names1 & names2):
        reqs1 = set(kde1[name]["requirements"])
        reqs2 = set(kde2[name]["requirements"])

        for req in sorted(reqs1 - reqs2):
            differences.append(
                f"{kde1[name]['name']},ABSENT-IN-{file2_name},PRESENT-IN-{file1_name},{req}"
            )

        for req in sorted(reqs2 - reqs1):
            differences.append(
                f"{kde2[name]['name']},ABSENT-IN-{file1_name},PRESENT-IN-{file2_name},{req}"
            )

    with open(output_file, "w", encoding="utf-8") as f:
        if differences:
            f.write("\n".join(differences))
        else:
            f.write("NO DIFFERENCES IN REGARDS TO ELEMENT REQUIREMENTS")

    return differences


def find_yaml_pairs():
    yaml_files = [
        file for file in os.listdir(OUTPUT_DIR)
        if file.endswith("-kdes.yaml")
    ]

    grouped = defaultdict(list)

    for file in yaml_files:
        # Example:
        # cis-r1_cis-r3_cis-r1-kdes.yaml
        # pair name should be: cis-r1_cis-r3
        parts = file.replace("-kdes.yaml", "").split("_")

        if len(parts) < 3:
            continue

        pair_name = "_".join(parts[0:2])
        grouped[pair_name].append(file)

    yaml_pairs = []

    for pair_name, files in grouped.items():
        if len(files) == 2:
            yaml_pairs.append((pair_name, files[0], files[1]))
        elif len(files) == 1:
            # Handles same-file pair like cis-r1 + cis-r1.
            yaml_pairs.append((pair_name, files[0], files[0]))

    return yaml_pairs


def run_task2():
    os.makedirs(COMPARATOR_OUTPUT_DIR, exist_ok=True)

    yaml_pairs = find_yaml_pairs()

    for pair_name, file1, file2 in yaml_pairs:
        yaml_file1 = os.path.join(OUTPUT_DIR, file1)
        yaml_file2 = os.path.join(OUTPUT_DIR, file2)

        name_output = os.path.join(
            COMPARATOR_OUTPUT_DIR,
            f"{pair_name}_element_name_differences.txt"
        )

        requirement_output = os.path.join(
            COMPARATOR_OUTPUT_DIR,
            f"{pair_name}_element_requirement_differences.txt"
        )

        print(f"Comparing {file1} and {file2}")

        compare_kde_names(
            yaml_file1,
            yaml_file2,
            name_output
        )

        compare_kde_names_and_requirements(
            yaml_file1,
            yaml_file2,
            requirement_output
        )

        print(f"Saved {name_output}")
        print(f"Saved {requirement_output}")


if __name__ == "__main__":
    run_task2()