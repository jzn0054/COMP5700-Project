import task1


def test_extract_requirements():
    pages = [
        "3.1.1 Ensure that the kubeconfig file permissions are set to 644 or more restrictive (Automated). "
        "3.1.2 Ensure that the kubelet kubeconfig file ownership is set to root:root (Manual)."
    ]

    result = task1.extract_requirements(pages)

    assert len(result) == 2
    assert "kubeconfig file permissions" in result[0]
    assert "root:root" in result[1]


def test_split_into_batches():
    items = list(range(31))

    batches = task1.split_into_batches(items, batch_size=15)

    assert len(batches) == 3
    assert len(batches[0]) == 15
    assert batches[2] == [30]


def test_format_requirements():
    requirements = [
        "2.1.1 Enable audit Logs (Automated)",
        "5.4.1 Restrict Access to the Control Plane Endpoint (Automated)"
    ]

    result = task1.format_requirements(requirements)

    assert "- 2.1.1 Enable audit Logs (Automated)" in result
    assert "- 5.4.1 Restrict Access to the Control Plane Endpoint (Automated)" in result


def test_build_zero_shot_prompt():
    prompt = task1.build_zero_shot_prompt(
        ["2.1.1 Enable audit Logs (Automated)"],
        ["5.4.1 Restrict Access to the Control Plane Endpoint (Automated)"]
    )

    assert "You are a security requirements analyzer" in prompt
    assert "Document 1 Requirements" in prompt
    assert "Document 2 Requirements" in prompt
    assert "audit Logs" in prompt


def test_build_few_shot_prompt():
    prompt = task1.build_few_shot_prompt(
        ["2.1.1 Enable audit Logs (Automated)"],
        ["5.4.1 Restrict Access to the Control Plane Endpoint (Automated)"]
    )

    assert "Example 1" in prompt
    assert "Output YAML" in prompt
    assert "Return ONLY valid YAML" in prompt


def test_build_chain_of_thought_prompt():
    prompt = task1.build_chain_of_thought_prompt(
        ["2.1.1 Enable audit Logs (Automated)"],
        ["5.4.1 Restrict Access to the Control Plane Endpoint (Automated)"]
    )

    assert "Carefully analyze" in prompt
    assert "Do NOT show your reasoning" in prompt
    assert "element1" in prompt


def test_clean_yaml():
    raw = """```yaml
element1:
  name: audit logs
  requirements:
    - 2.1.1 Enable audit Logs (Automated)
```"""

    cleaned = task1.clean_yaml(raw)

    assert cleaned.startswith("element1:")
    assert "```" not in cleaned


def test_parse_yaml():
    response = """```yaml
element1:
  name: audit logs
  requirements:
    - 2.1.1 Enable audit Logs (Automated)
```"""

    parsed = task1.parse_yaml(response)

    assert parsed["element1"]["name"] == "audit logs"
    assert parsed["element1"]["requirements"][0] == "2.1.1 Enable audit Logs (Automated)"


def test_combine_kdes():
    data = [
        {
            "element1": {
                "name": "audit logs",
                "requirements": ["req1"]
            }
        },
        {
            "element1": {
                "name": "audit logs",
                "requirements": ["req2"]
            }
        }
    ]

    combined = task1.combine_kdes(data)

    assert combined["element1"]["name"] == "audit logs"
    assert "req1" in combined["element1"]["requirements"]
    assert "req2" in combined["element1"]["requirements"]


def test_make_filename():
    result = task1.make_filename("cis-r1_cis-r3", "cis-r1.pdf")

    assert result == "cis-r1_cis-r3_cis-r1-kdes.yaml"