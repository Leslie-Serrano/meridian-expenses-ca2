# Meridian Expenses — Automated Security Testing Pipeline

## 1. Project Overview

**Module:** Secure Programming and Scripting — CA2  
**Programme:** MSc Cybersecurity  
**Institution:** CCT College Dublin  
**Application:** Meridian Expenses  
**Technology:** Python, Flask and SQLite

Meridian Expenses is a staff expense management application originally provided as an intentionally vulnerable teaching artefact for CA1.

This CA2 project extends the remediated application by implementing an automated security testing pipeline integrating Static Application Security Testing (SAST), Software Composition Analysis (SCA), secret detection and custom scripted security tests.

The pipeline is integrated into GitHub Actions and enforced through mandatory security checks and branch protection rules.

## 2. Project Objectives

- Automate source code security analysis.
- Identify known vulnerabilities in application dependencies.
- Detect hardcoded secrets in source code and Git history.
- Validate application-specific authorisation and business logic controls.
- Enforce security thresholds through continuous integration.
- Prevent insecure changes from being merged into the main branch.
- Evaluate the effectiveness and limitations of automated security testing.

## 3. Security Testing Tools

| Tool | Version | Purpose |
|---|---|---|
| Python | 3.13.14 (local) | Application runtime |
| Flask | 3.1.3 | Web application framework |
| Bandit | 1.9.4 | Static application security testing |
| pip-audit | 2.10.1 | Dependency vulnerability scanning |
| Gitleaks | 8.30.1 | Source code and Git history secret detection |
| pytest | 9.2.0 | Custom automated security testing |
| GitHub Actions | Cloud-hosted | Continuous integration and security enforcement |

## 4. Project Structure

```
meridian-expenses-ca2/
├── .github/
│   └── workflows/
│       └── security.yml
├── receipts/
├── templates/
├── tests/
│   ├── conftest.py
│   ├── test_authorisation.py
│   ├── test_business_logic.py
│   └── test_setup.py
├── .gitignore
├── .gitleaks.toml
├── app.py
├── seed.py
├── requirements.txt
├── requirements-dev.txt
└── README.md
```

The database, virtual environment, caches and generated security reports are excluded from Git version control. The database is generated using `seed.py`.

## 5. Prerequisites

- Python 3.13
- Git
- Gitleaks 8.30.1 for local secret scanning
- Internet access for dependency installation and vulnerability database queries

## 6. Installation

Clone the repository:

```bash
git clone https://github.com/Leslie-Serrano/meridian-expenses-ca2.git
cd meridian-expenses-ca2
```

### Windows PowerShell

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pip install -r requirements-dev.txt
python -m pip check
```

### Linux or macOS

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pip install -r requirements-dev.txt
python -m pip check
```

Expected dependency compatibility result:

```
No broken requirements found.
```

## 7. Application Configuration

The Flask secret key is supplied through an environment variable rather than being hardcoded.

### Windows PowerShell

```powershell
$env:MERIDIAN_SECRET_KEY = (python -c "import secrets; print(secrets.token_hex(32))")
```

### Linux or macOS

```bash
export MERIDIAN_SECRET_KEY=$(python -c 'import secrets; print(secrets.token_hex(32))')
```

Generate the synthetic database:

```bash
python seed.py
```

**Warning:** Running `seed.py` replaces the existing sample database. It should only be used with laboratory data.

Start the application:

```bash
python app.py
```

Access the application at:

http://127.0.0.1:5000

The application must remain restricted to localhost.

## 8. Sample Accounts

The application contains synthetic laboratory accounts.

| Username | Password | Role |
|---|---|---|
| jdoe | password1 | staff |
| rsmith | letmein | staff |
| achen | Summer2026 | finance |
| admin | admin | admin |

These credentials are provided exclusively for academic testing and are unsuitable for production use.

## 9. Running Security Tests Locally

### 9.1 Static Application Security Testing — Bandit

Create a directory for generated reports.

Windows PowerShell:

```powershell
New-Item -ItemType Directory -Path reports -Force
```

Linux or macOS:

```bash
mkdir -p reports
```

Run the complete static analysis:

```bash
python -m bandit app.py seed.py -f screen
```

Generate a JSON report:

```bash
python -m bandit app.py seed.py -f json -o reports/bandit.json
```

Apply the blocking security threshold:

```bash
python -m bandit app.py seed.py -ll
```

Medium- and high-severity findings block the security gate. Low-severity findings are retained for review but do not independently block integration.

### 9.2 Software Composition Analysis — pip-audit

```bash
python -m pip_audit -r requirements.txt
```

Generate a structured report:

```bash
python -m pip_audit -r requirements.txt -f json -o reports/pip-audit.json
```

Known vulnerabilities without an approved exception cause the security gate to fail.

### 9.3 Secret Detection — Gitleaks

Scan the current source code:

```bash
gitleaks dir . --config .gitleaks.toml --redact --report-format json --report-path reports/gitleaks.json
```

Scan the Git history reachable from the evaluated commit:

```bash
gitleaks git . --config .gitleaks.toml --log-opts="HEAD" --redact --report-format json --report-path reports/gitleaks-history.json
```

The configuration extends the default Gitleaks rules with a custom detection rule named `flask-hardcoded-secret-key`.

This rule was introduced after the default configuration failed to identify a known hardcoded Flask secret in the original application.

### 9.4 Custom Security Tests — pytest

Initialise the synthetic database before testing.

```bash
python seed.py
python -m pytest tests/ -v
```

Generate a JUnit XML report:

```bash
python -m pytest tests/ -v --junitxml=reports/pytest-security.xml
```

Expected result for the corrected application:

```
12 passed
```

The tests use isolated temporary database copies through pytest fixtures, `tmp_path` and `monkeypatch`.

## 10. Custom Security Test Coverage

| Security control | Test cases | CWE |
|---|---:|---|
| Horizontal access control — IDOR | 1 | CWE-639 |
| Role-based export authorisation | 2 | CWE-862 |
| Invalid expense amount validation | 6 | CWE-20 |
| Valid expense amount validation | 2 | CWE-20 |
| Application availability | 1 | N/A |
| Total | 12 | |

The tests verify HTTP responses, absence of restricted information in unauthorised responses and database record counts where applicable.

## 11. Continuous Integration

The automated workflow is located at:

```
.github/workflows/security.yml
```

The workflow executes automatically on pushes to `main`, pull requests targeting `main` and manual workflow dispatch.

The workflow performs the following operations:

1. Repository checkout.
2. Python environment configuration.
3. Application and security dependency installation.
4. Bandit static analysis.
5. Dependency vulnerability scanning.
6. Gitleaks source code scanning.
7. Gitleaks historical secret scanning.
8. Synthetic database initialisation.
9. Automated pytest execution.
10. Security report publication.
11. Final security threshold evaluation.

GitHub Actions dependencies are pinned using full commit SHA references. The Gitleaks container image is pinned using a SHA-256 digest.

The workflow uses read-only repository permissions.

## 12. Security Thresholds

| Control | Blocking condition | Non-blocking condition |
|---|---|---|
| Bandit | Medium or High severity finding | Low severity finding |
| pip-audit | Known vulnerability | None configured |
| Gitleaks | Secret detected | None configured |
| pytest | Failed test | None |
| Tool execution | Execution error | None |

The final security gate evaluates the original outcomes of individual security checks and returns a failure if any mandatory control is unsuccessful.

Security reports are retained as GitHub Actions artifacts for 30 days.

## 13. Branch Protection

The main branch is protected through:

- Mandatory pull requests.
- Required successful security status checks.
- Up-to-date branch requirements.
- Prevention of administrative bypass while the configured rule remains active.

The required status check is named **Security Gate**.

## 14. Controlled Vulnerability Demonstration

A synthetic hardcoded Flask secret was introduced into the isolated branch:

```
demo/vulnerability-detection
```

The experiment was performed exclusively for academic security testing.

| Security control | Corrected baseline | Vulnerable branch |
|---|---|---|
| Bandit security gate | PASS | PASS — Low-severity finding |
| pip-audit | PASS | PASS |
| Gitleaks source | PASS | FAIL |
| Gitleaks history | PASS | FAIL |
| pytest | PASS | PASS |
| Final Security Gate | PASS | FAIL |
| Pull request integration | N/A | BLOCKED |

The experimental pull request was closed without merging the vulnerable code into the main branch.

## 15. Historical Secret Scanning Refinement

The initial historical scan used:

```
--log-opts="--all"
```

Following the vulnerability demonstration, this configuration caused the corrected main branch to fail because the experimental branch remained within the scope of the historical scan.

The configuration was subsequently refined to:

```
--log-opts="HEAD"
```

This limits historical scanning to commits reachable from the evaluated commit.

The correction was submitted through a separate pull request, passed the mandatory security checks and was merged into main.

The final pipeline execution successfully passed all five security checks.

## 16. Security Regression Testing

Regression testing was performed locally using an isolated Git worktree and synthetic database.

The same custom tests were executed against the corrected application and the original vulnerable application.

| Test category | Corrected application | Original vulnerable application |
|---|---|---|
| IDOR | 1 passed | 1 failed |
| Export authorisation | 2 passed | 2 inconclusive due to compatibility errors |
| Invalid amount validation | 6 passed | 6 failed |
| Valid amount validation | 2 passed | 2 passed |
| Application availability | 1 passed | Not rerun |

The IDOR regression returned HTTP 200 instead of the expected HTTP 404.

The invalid amount tests returned HTTP 302 instead of the expected HTTP 400.

The legacy export implementation encountered Windows compatibility errors involving the external SQLite executable and Linux-style temporary file paths.

After restoring the corrected application, all 12 tests passed again.

The regression experiment was performed locally and was not merged into or published as part of the main branch.

## 17. Known Limitations

- Bandit does not fully understand application-specific authorisation or business logic.
- Dependency scanning depends on the availability and accuracy of vulnerability databases.
- Gitleaks detection is limited by its configured patterns and scanning scope.
- Custom scripted tests cover defined scenarios rather than every possible attack path.
- The regression tests bypass the login process by configuring authenticated test sessions.
- Invalid amount regression failures establish incorrect HTTP behaviour but do not independently establish that every invalid value was stored.
- Historical scanning is restricted to the evaluated commit ancestry and is not a complete repository-wide audit.
- Legacy application portability issues prevented conclusive export authorisation regression results.
- Dependency tool versions are pinned, but all transitive dependencies are not fully locked.
- Passing the security pipeline does not guarantee that the application is free from vulnerabilities.

Periodic repository-wide secret scanning, additional authentication tests and further dynamic security testing are recommended complementary controls.

## 18. Security and Ethical Considerations

This project is an academic teaching artefact.

- All application data and laboratory credentials are synthetic.
- Testing is restricted to the authorised application and controlled laboratory environments.
- The application must not be deployed publicly.
- No real credentials or personal financial information should be introduced.
- Experimental vulnerable code must not be merged into the protected main branch.

The original Meridian Expenses teaching artefact was provided by CCT College Dublin for CA1. This CA2 implementation builds upon the remediated application.

## 19. Repository

https://github.com/Leslie-Serrano/meridian-expenses-ca2

Security testing evidence, experimental reports and the AI Fluency declaration are documented separately in the accompanying academic submission.