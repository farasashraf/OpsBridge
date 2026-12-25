# Security Policy

## Supported Versions

Security fixes are applied to the latest minor release and the `main` branch.

| Version | Supported |
| :--- | :--- |
| `0.1.x` / `main` | Yes |

## Reporting a Vulnerability

Please **do not** report security vulnerabilities through public GitHub issues or pull requests.

Report vulnerabilities privately using one of the following channels:

1. **GitHub Security Advisories** (preferred): open a private advisory at
   <https://github.com/farasashraf/OpsBridge/security/advisories/new>.
2. **Maintainer Email**: `farasashraf140@gmail.com` with `[SECURITY] OpsBridge` in the subject line.

Please include:
- A clear description of the vulnerability and potential impact.
- Steps to reproduce or a minimal proof of concept.
- Affected files, endpoints, or configuration settings.

You can expect an initial acknowledgment within a few business days and coordination on a fix before public disclosure.

## Security Architecture & Secrets

- **Policy & Prompt-Injection Guardrails:** OpsBridge evaluates operational inputs for PO price mismatches (>5% tolerance), duplicate invoices, unapproved vendors, missing ERP references, and adversarial prompt-injection overrides, routing flagged mutations to the Human-in-the-Loop (HITL) approval queue with an immutable audit log.
- **Secret Handling:** Copy `.env.example` to `.env` for local configuration and never commit `.env`, `.env.local`, API keys (such as `OPENAI_API_KEY`), or credentials to version control.
- **Demo Mode Default:** By default `LLM_PROVIDER=demo` runs deterministically offline with no external API keys required.
