# Rolemint

A Django recruitment portal for candidates, recruiters and administrators. Rolemint tracks applications from the first submission to a hiring decision, with a separate workspace for each role.

![Rolemint job search homepage](previews/home1366.png)

| Workspace | Features |
| --- | --- |
| [Candidate](previews/candidate1366.png) | Search by role, location and pay, bookmark openings, apply with a PDF résumé and track progress. |
| [Recruiter](previews/recruiter1366.png) | Publish openings, review applicants on a hiring board, update stages and export CSV reports. |
| [Administration](previews/staff1366.png) | Manage users, companies and postings with Django permissions. |

## Screenshots

| Candidate dashboard | Recruiter dashboard | Platform dashboard |
| --- | --- | --- |
| [![Candidate dashboard](previews/candidate1366.png)](previews/candidate1366.png) | [![Recruiter dashboard](previews/recruiter1366.png)](previews/recruiter1366.png) | [![Platform dashboard](previews/staff1366.png)](previews/staff1366.png) |

[Browse all 28 screenshots](SCREENSHOTS.md) · [Hiring pipeline](previews/pipeline.png) · [Analytics](previews/analytics.png) · [Mobile views](SCREENSHOTS.md#mobile-and-tablet)

## Technology

Python, Django 5.2, Oracle Database 21c XE, HTML, CSS and JavaScript. The application stores submitted résumés as Oracle BLOBs. Each application retains its own copy when the candidate updates their profile.

## Run the tests without Oracle

From the repository root in Windows PowerShell, create an environment and install the dependencies. The test command uses a disposable in-memory database.

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe manage.py test --settings=config.test_settings
```

See [testing and browser checks](TESTING.md) and the [feature summary](UPGRADE.md).

## Windows setup in VS Code

1. Install 64-bit Python 3.14, VS Code with the Python extension and access to a running Oracle Database. A local Oracle Database 21c XE installation with an open XEPDB1 service is one option. An Oracle client alone cannot host the data. The Python driver uses thin mode and the setup script uses SQL*Plus. You can also run the SQL script with SQL Developer in script mode.
2. If you already installed the test dependencies above, reuse that environment. In VS Code open the repository folder containing manage.py. In Terminal → New Terminal choose PowerShell. Use the virtual environment executable directly to avoid activation policy issues.

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Select .venv\Scripts\python.exe in Python → Select Interpreter.

3. Skip schema creation if a DBA has already provisioned a dedicated schema. For a **new local development schema**, connect to the target pluggable database with a PDB administrator. Replace the service name if yours differs. The script assumes USERS and TEMP exist. Run these commands from the project root.

```powershell
sqlplus system@localhost:1521/XEPDB1
```

At the SQL prompt, confirm the container is your intended PDB before running the script.

```sql
SHOW CON_NAME
@database/create_user.sql
EXIT
```

Use a long random password starting with a letter and containing letters and digits for the SQL*Plus prompt. The script creates JOBPORTAL with a 500 MB quota. Increase the quota as résumé storage grows. Keep administrative credentials out of Django.

4. Configure Django. The wizard asks for the DSN, schema and schema password. Press Enter for localhost:1521/XEPDB1 and jobportal if appropriate. It generates a random Django key and a private .env with DEBUG=1 for local development. To change settings later edit .env directly. Environment variables take priority.

```powershell
.\.venv\Scripts\python.exe configure.py
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py verify_portal
.\.venv\Scripts\python.exe manage.py createsuperuser
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
```

Enter a unique username, email and password when creating the administrator. Visit http://127.0.0.1:8000/ and sign in with your username. The portal dashboard is at /dashboard/ and Django administration is at /admin/. Use Ctrl+C to stop the server.

## Optional demo

Run the following after migrating to populate six fictional companies and job postings. These accounts have no usable passwords on creation. The second command assigns a password to the first demo recruiter if you want to review applications as that employer.

```powershell
.\.venv\Scripts\python.exe manage.py demo
.\.venv\Scripts\python.exe manage.py changepassword demo_employer_1
```

For an end-to-end presentation, use separate browser profiles.

1. Register a recruiter through For employers. Save the company profile. Post a published job with a future deadline. Uncheck Published to close it. Delete is available for postings without applications.
2. Register a candidate. Enter skills, upload a valid unencrypted PDF up to 5 MB and save the profile. Search by keyword, city, type, work mode or annual INR pay. Save a job, open it and submit a cover letter. Each submission takes its own copy of the résumé. Employers can see the applicant's current profile and contact email.
3. Open the recruiter's inbox. Review the application, download the submitted PDF and change the stage to Interview. Review the stage breakdown and per-job totals in Reports. Check the candidate's inbox and history.
4. The candidate may withdraw an active application. Hired, Rejected and Withdrawn are final. One submission is allowed per candidate and posting. Staff can manage users, company records, jobs and applications. Change stages through the portal to preserve history. Use the Django View application permission for cross-company access to applicant details and submitted résumés. Change application also permits hiring decisions. Reserve these permissions for trusted staff. Grant View job, View user and View company separately for their respective administration panels. Only superusers can assign administrative privileges in the portal user editor. Use a superuser for full Django admin permissions.

## Testing and troubleshooting

```powershell
.\.venv\Scripts\python.exe manage.py test --settings=config.test_settings
.\.venv\Scripts\python.exe manage.py verify_portal
```

The first command runs the automated Django suite on a disposable in-memory SQLite database. That settings module refuses normal server startup. The second command uses your configured Oracle schema after migration. It creates temporary users and a job, submits a PDF, verifies the downloaded bytes, updates status, checks notifications and loads reports. It rolls back the rows. Oracle identity counters may advance. An ordinary manage.py check does not verify database connectivity.

- Connection refused or DPY-6005 usually means the listener is unreachable. Check host, port, Oracle service and listener status. For a service-name error check that the PDB is open and ORACLE_DSN matches the registered service, such as localhost:1521/XEPDB1 on XE.
- For ORA-01017 check ORACLE_USER and ORACLE_PASSWORD against the same PDB. For insufficient privileges or quota errors ask the DBA to check database/create_user.sql.
- For missing tables run manage.py showmigrations and migrate using the same settings. Keep the included initial migration. It defines the portal schema along with Django's built-in migrations.
- To run the full suite against Oracle, use a dedicated isolated Oracle test environment with Django Oracle test schema creation privileges and run manage.py test without the settings override. Never grant database administration rights to the portal schema for testing.

## Architecture and deployment boundaries

config/settings.py selects Oracle and reads .env. config/urls.py maps HTTP requests to portal/views.py. portal/models.py defines the custom user, one-to-one candidate and company profiles, company jobs, saved pairs, applications, events and notices. portal/forms.py handles validation. templates/ and static/ contain the interface. portal/admin.py configures Django administration.

Application stage changes and notification writes run in a transaction. Server-side queries restrict recruiter access by company and candidate access by account. PDFs are served through authenticated download endpoints. The project uses Django session authentication, password validation, template escaping and CSRF protection.

Before exposing this development project publicly, set DEBUG=0 and ALLOWED_HOSTS to your actual comma-separated hosts, configure HTTPS and a production WSGI server, serve collected static files, isolate migration privileges, set upload limits at the proxy, add malware scanning and login rate limits, and plan backups and applicant data retention. Run manage.py collectstatic and manage.py check --deploy. Never commit .env.
