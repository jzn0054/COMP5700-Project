import os
import re
import yaml
import torch
import PyPDF2
from transformers import pipeline


MODEL_NAME = "google/gemma-3-1b-it"
OUTPUT_DIR = "task1_outputs"
LLM_LOG_FILE = os.path.join(OUTPUT_DIR, "llm_outputs.txt")

gemma_pipe = None


def load_documents(file1, file2):
    doc1 = read_pdf_document(file1)
    doc2 = read_pdf_document(file2)

    doc1["requirements"] = extract_requirements(doc1["pages"])
    doc2["requirements"] = extract_requirements(doc2["pages"])

    return {
        file1: doc1,
        file2: doc2
    }


def read_pdf_document(filename):
    base_path = os.path.dirname(os.path.abspath(__file__))
    pdf_path = os.path.join(base_path, filename)

    if not os.path.exists(pdf_path):
        raise FileNotFoundError(f"Could not find PDF: {pdf_path}")

    if not filename.lower().endswith(".pdf"):
        raise ValueError(f"File must be a PDF: {filename}")

    document = {
        "file_name": filename,
        "pages": [],
        "full_text": ""
    }

    try:
        with open(pdf_path, "rb") as file:
            reader = PyPDF2.PdfReader(file)

            if len(reader.pages) == 0:
                raise ValueError(f"PDF has no pages: {filename}")

            for page in reader.pages:
                text = page.extract_text()
                if text:
                    document["pages"].append(text)

    except PyPDF2.errors.PdfReadError as error:
        raise RuntimeError(f"Could not read PDF file {filename}: {error}")

    document["full_text"] = "\n".join(document["pages"])

    if not document["full_text"].strip():
        raise ValueError(f"No readable text found in {filename}")

    return document


def extract_requirements(pages):
    requirements = []
    seen = set()

    pattern = re.compile(
        r'(\d+(?:\.\d+)+\s+(?:Ensure|Enable|Minimize|Restrict|Prefer|Manage|Create|'
        r'Consider|Limit|Avoid|Apply|Encrypt)\b.*?\((?:Manual|Automated)\))',
        re.IGNORECASE
    )

    for page in pages:
        cleaned_page = " ".join(page.split())

        for match in pattern.finditer(cleaned_page):
            req = match.group(1).strip()

            if req not in seen:
                requirements.append(req)
                seen.add(req)

    return requirements


def split_into_batches(items, batch_size=15):
    return [items[i:i + batch_size] for i in range(0, len(items), batch_size)]


def format_requirements(requirements):
    if not requirements:
        return "- No requirements found."

    return "\n".join(f"- {req}" for req in requirements)


def build_zero_shot_prompt(reqs1, reqs2):
    return f"""
You are a security requirements analyzer.

A Key Data Element, or KDE, is a security-related noun phrase from a requirement.
Examples of KDEs include:
- kubeconfig file permissions
- kubelet configuration file ownership
- audit logs
- service account tokens
- Kubernetes secrets
- network policies
- control plane endpoint
- private endpoint
- container registries

Your task:
1. Read the requirement lists.
2. Identify security requirements.
3. Extract KDEs by focusing on important nouns and noun phrases.
4. Group all requirements that refer to the same KDE.
5. Return ONLY valid YAML.

Use exactly this YAML format:

element1:
  name: KDE name
  requirements:
    - requirement 1
    - requirement 2

element2:
  name: KDE name
  requirements:
    - requirement 1

Document 1 Requirements:
{format_requirements(reqs1)}

Document 2 Requirements:
{format_requirements(reqs2)}
"""


def build_few_shot_prompt(reqs1, reqs2):
    return f"""
You are a security requirements analyzer.

A Key Data Element, or KDE, is a security-related noun phrase from a requirement.
The KDE should usually be a noun phrase, not a full sentence.

Example 1:

Input requirements:
Ensure that the kubeconfig file permissions are set to 644 or more restrictive.
Ensure that the kubelet kubeconfig file ownership is set to root:root.

Output YAML:
element1:
  name: kubeconfig file permissions
  requirements:
    - Ensure that the kubeconfig file permissions are set to 644 or more restrictive.
element2:
  name: kubelet kubeconfig file ownership
  requirements:
    - Ensure that the kubelet kubeconfig file ownership is set to root:root.

Example 2:

Input requirements:
Enable audit Logs.
Ensure audit logs are collected and managed.
Ensure Kubernetes Secrets are encrypted using Customer Master Keys managed in AWS KMS.

Output YAML:
element1:
  name: audit logs
  requirements:
    - Enable audit Logs.
    - Ensure audit logs are collected and managed.
element2:
  name: Kubernetes Secrets
  requirements:
    - Ensure Kubernetes Secrets are encrypted using Customer Master Keys managed in AWS KMS.

Example 3:

Input requirements:
Minimize access to secrets.
Ensure that Service Account Tokens are only mounted where necessary.
Ensure that all Namespaces have Network Policies defined.

Output YAML:
element1:
  name: secrets
  requirements:
    - Minimize access to secrets.
element2:
  name: Service Account Tokens
  requirements:
    - Ensure that Service Account Tokens are only mounted where necessary.
element3:
  name: Network Policies
  requirements:
    - Ensure that all Namespaces have Network Policies defined.

Now analyze the requirements below.

Rules:
- Extract KDEs as noun phrases.
- Group similar requirements under the same KDE.
- Return ONLY valid YAML.
- Do not include explanations.

Use this format:

element1:
  name: KDE name
  requirements:
    - requirement 1
    - requirement 2

Document 1 Requirements:
{format_requirements(reqs1)}

Document 2 Requirements:
{format_requirements(reqs2)}
"""


def build_chain_of_thought_prompt(reqs1, reqs2):
    return f"""
You are a security requirements analyzer.

Carefully analyze the requirement lists internally.

Think about:
1. Which lines are security requirements.
2. Which nouns or noun phrases represent security-related KDEs.
3. Which requirements map to each KDE.
4. Which KDEs appear in multiple requirements.

Do NOT show your reasoning.
Return ONLY the final valid YAML.

Use exactly this format:

element1:
  name: KDE name
  requirements:
    - requirement 1
    - requirement 2

element2:
  name: KDE name
  requirements:
    - requirement 1

Document 1 Requirements:
{format_requirements(reqs1)}

Document 2 Requirements:
{format_requirements(reqs2)}
"""


def get_gemma_pipeline():
    global gemma_pipe

    if gemma_pipe is None:
        gemma_pipe = pipeline(
            "text-generation",
            model=MODEL_NAME,
            device="cpu",
            torch_dtype=torch.bfloat16
        )

    return gemma_pipe


def run_gemma(prompt):
    pipe = get_gemma_pipeline()

    messages = [[
        {
            "role": "system",
            "content": [{"type": "text", "text": "You are a cybersecurity requirements analyzer."}]
        },
        {
            "role": "user",
            "content": [{"type": "text", "text": prompt}]
        }
    ]]

    output = pipe(messages, max_new_tokens=500)
    return output[0][0]["generated_text"][-1]["content"]


def clean_yaml(text):
    text = text.strip()

    code_block_match = re.search(
        r"```(?:yaml)?\s*(.*?)```",
        text,
        flags=re.IGNORECASE | re.DOTALL
    )

    if code_block_match:
        text = code_block_match.group(1).strip()

    text = re.sub(r"^```(?:yaml)?\s*", "", text, flags=re.IGNORECASE)
    text = re.sub(r"\s*```$", "", text)

    element_start = text.find("element1:")
    if element_start != -1:
        text = text[element_start:]

    return text.strip()


def parse_yaml(response):
    cleaned = clean_yaml(response)

    try:
        parsed = yaml.safe_load(cleaned)

        if isinstance(parsed, dict):
            return parsed

    except yaml.YAMLError as error:
        print("YAML parsing failed:", error)

    return {
        "element1": {
            "name": "unparsed_output",
            "requirements": [response]
        }
    }


def combine_kdes(results):
    merged = {}

    for result in results:
        if not isinstance(result, dict):
            continue

        for element in result.values():
            if not isinstance(element, dict):
                continue

            name = str(element.get("name", "")).strip()
            reqs = element.get("requirements", [])

            if not name:
                continue

            if not isinstance(reqs, list):
                reqs = [str(reqs)]

            key = name.lower()

            if key not in merged:
                merged[key] = {
                    "name": name,
                    "requirements": []
                }

            for req in reqs:
                req = str(req).strip()
                if req and req not in merged[key]["requirements"]:
                    merged[key]["requirements"].append(req)

    final_output = {}

    for index, value in enumerate(merged.values(), start=1):
        final_output[f"element{index}"] = value

    return final_output


def log_llm_output(prompt, prompt_type, output, pair_name, doc_name, chunk_number):
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    with open(LLM_LOG_FILE, "a", encoding="utf-8") as file:
        file.write("*LLM Name*\n")
        file.write("Gemma-3-1B\n\n")

        file.write("*Prompt Used*\n")
        file.write(prompt + "\n\n")

        file.write("*Prompt Type*\n")
        file.write(prompt_type + "\n\n")

        file.write("*Pair*\n")
        file.write(pair_name + "\n\n")

        file.write("*Document*\n")
        file.write(doc_name + "\n\n")

        file.write("*Chunk Number*\n")
        file.write(str(chunk_number) + "\n\n")

        file.write("*LLM Output*\n")
        file.write(output + "\n\n")

        file.write("=" * 80 + "\n\n")


def identify_kdes_for_document(document, other_document, pair_name):
    batches1 = split_into_batches(document["requirements"], batch_size=15)
    batches2 = split_into_batches(other_document["requirements"], batch_size=15)

    total_batches = max(len(batches1), len(batches2))
    chain_outputs = []

    for index in range(total_batches):
        reqs1 = batches1[index] if index < len(batches1) else []
        reqs2 = batches2[index] if index < len(batches2) else []

        zero_prompt = build_zero_shot_prompt(reqs1, reqs2)
        zero_output = run_gemma(zero_prompt)
        log_llm_output(
            zero_prompt,
            "zero-shot",
            zero_output,
            pair_name,
            document["file_name"],
            index + 1
        )

        few_prompt = build_few_shot_prompt(reqs1, reqs2)
        few_output = run_gemma(few_prompt)
        log_llm_output(
            few_prompt,
            "few-shot",
            few_output,
            pair_name,
            document["file_name"],
            index + 1
        )

        cot_prompt = build_chain_of_thought_prompt(reqs1, reqs2)
        cot_output = run_gemma(cot_prompt)
        log_llm_output(
            cot_prompt,
            "chain-of-thought",
            cot_output,
            pair_name,
            document["file_name"],
            index + 1
        )

        parsed = parse_yaml(cot_output)
        chain_outputs.append(parsed)

    return combine_kdes(chain_outputs)


def make_filename(pair_name, doc_name):
    base = doc_name.replace(".pdf", "")
    return f"{pair_name}_{base}-kdes.yaml"


def save_yaml(data, filename):
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    path = os.path.join(OUTPUT_DIR, filename)

    with open(path, "w", encoding="utf-8") as file:
        yaml.dump(data, file, sort_keys=False, allow_unicode=True)

    return path


def run_task1():
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    if os.path.exists(LLM_LOG_FILE):
        os.remove(LLM_LOG_FILE)

    pairs = [
        ("cis-r1.pdf", "cis-r1.pdf"),
        ("cis-r1.pdf", "cis-r2.pdf"),
        ("cis-r1.pdf", "cis-r3.pdf"),
        ("cis-r1.pdf", "cis-r4.pdf"),
        ("cis-r2.pdf", "cis-r2.pdf"),
        ("cis-r2.pdf", "cis-r3.pdf"),
        ("cis-r2.pdf", "cis-r4.pdf"),
        ("cis-r3.pdf", "cis-r3.pdf"),
        ("cis-r3.pdf", "cis-r4.pdf"),
    ]

    for file1, file2 in pairs:
        pair_name = f"{file1.replace('.pdf', '')}_{file2.replace('.pdf', '')}"

        print(f"\nProcessing {pair_name}")

        documents = load_documents(file1, file2)
        doc1 = documents[file1]
        doc2 = documents[file2]

        kde1 = identify_kdes_for_document(doc1, doc2, pair_name)
        file1_output = make_filename(pair_name, file1)
        save_yaml(kde1, file1_output)
        print("Saved:", file1_output)

        if file1 != file2:
            kde2 = identify_kdes_for_document(doc2, doc1, pair_name)
            file2_output = make_filename(pair_name, file2)
            save_yaml(kde2, file2_output)
            print("Saved:", file2_output)


if __name__ == "__main__":
    run_task1()