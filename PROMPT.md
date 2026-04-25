# PROMPT.md

## Zero-Shot

```text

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
- 2.1.1 Enable audit Logs (Automated)

Document 2 Requirements:
- 5.4.1 Restrict Access to the Control Plane Endpoint (Automated)

```

## Few-Shot

```text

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
- 2.1.1 Enable audit Logs (Automated)

Document 2 Requirements:
- 5.4.1 Restrict Access to the Control Plane Endpoint (Automated)

```

## Chain-of-Thought

```text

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
- 2.1.1 Enable audit Logs (Automated)

Document 2 Requirements:
- 5.4.1 Restrict Access to the Control Plane Endpoint (Automated)

```
