# Security Policy

## Project scope

This repository is a local portfolio demonstration built entirely with synthetic trade data. It is not a production banking, trading, settlement, reconciliation, or control system.

## Supported versions

Security fixes are applied to the latest version on the default branch.

## Reporting a vulnerability

Please do not publish suspected vulnerabilities in a public issue.

Use GitHub private vulnerability reporting when it is available for this repository. Include:

- A concise description of the issue
- The affected file and line
- Reproduction steps or a proof of concept
- The expected security impact
- Any suggested remediation

Do not include live API keys, customer information, real trade records, or other sensitive data in a report.

## Credential handling

The application expects users to enter their own OpenAI API key at runtime. The key is held in Streamlit session memory and passed to the OpenAI SDK. The application must not:

- Commit or hardcode a key
- Print or log a key
- Write a key to disk
- Include a key in screenshots, issues, or sample data

If a key is accidentally exposed, revoke it immediately from the OpenAI Platform and remove it from Git history before publishing.

## Production use

The repository has not been designed or approved for production use. Any production adaptation requires a new threat model and security review covering authentication, authorization, secrets management, audit logging, data privacy, operational resilience, model governance, and downstream action controls.
