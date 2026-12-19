# Rolemint test report

## Results

| Check | Result |
|---|---|
| Django system configuration with the Oracle backend loaded | Passed with no issues |
| Model changes against the existing migrations | No changes detected. Live migration history verified. |
| Original portal/migrations/0001_initial.py | Byte-for-byte match with original ZIP |
| Automated Django tests | All 16 passed using an isolated in-memory SQLite database |
| JavaScript syntax | Passed Node syntax check |
| Microsoft Edge browser suite | Passed 25 page/role checks at each of 1366×920, 820×1024 and 390×844 |
| Oracle XE Windows service and listener | Running. Local TCP 1521 accepted a connection. Listener reported xepdb1 READY. |
| Authenticated Oracle session and schema | Authenticated using the private ZIP settings. Oracle migration history is consistent and no migrations are pending. All 16 read-only page requests returned HTTP 200, including admin and public pages plus candidate and recruiter queries with unsaved test identities. Database writes were only tested in isolation. |

Django coverage includes registration, sign-in, account updates, role isolation, staff access, saved jobs, filters, postings, duplicate prevention, profile uploads, invalid and oversized files, résumé retrieval, expired jobs, notifications, status history, final decisions, stale submissions, dashboard counts, admin filters, CSV scoping, CSRF and both management commands.

The Edge run checked landing, registration, login, jobs, candidate settings, password page, saved jobs, inbox, company, job details, application form, all three dashboards, application list and board, reports, posting list and forms, review, admin index, jobs and accounts. The test checks HTTP status, viewport overflow and mobile navigation. It signs in with each role, submits a generated PDF, cancels then confirms a stage change and checks open-job counts. Screenshots were reviewed on selected pages. This is a smoke suite, not exhaustive browser or accessibility certification.

## Reproduce from the project root

Use the virtual environment described in README.md. Edge must be installed for the optional browser run.

```powershell
.\.venv\Scripts\python.exe manage.py test --settings=config.test_settings
.\.venv\Scripts\python.exe -m pip install playwright==1.66.1
.\.venv\Scripts\python.exe qa\browser.py
```

## Remaining checks

Use a configured development Oracle schema to run the following. The verification command adds temporary records inside a rolled-back transaction. Identity sequences can advance.

```powershell
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py showmigrations
.\.venv\Scripts\python.exe manage.py migrate --plan
.\.venv\Scripts\python.exe manage.py verify_portal
```

Apply migrations to an empty development schema before verify_portal. Verify Oracle-specific BLOB storage, date grouping, concurrent writes and the deployment's staff permissions. Test production HTTPS, error screens with DEBUG off, large datasets, malware scanning and other target browsers separately. PDF parsing validates file structure and size only. No penetration or load testing was performed.
