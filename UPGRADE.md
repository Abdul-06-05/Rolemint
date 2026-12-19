# Rolemint upgrade summary

The starting point was the existing 42-file JobPortal.zip. The working source matched that archive before editing. The package retains the Django project, portal application, Oracle driver, original migration, model fields, endpoints, demo command and rollback verification command. No database reset or data migration is required by this release.

## What changed

- The public website has a new job discovery page, local vector artwork, employer cards, work-mode shortcuts, INR formatting, search and filtering. All designs use local assets.
- Signed-in pages share a collapsible sidebar, keyboard-accessible links and dialogs, responsive cards and tables, form feedback, password visibility controls, notices and error views. Production 403, 404 and 500 templates are included.
- The candidate overview includes a weekly submission chart, applications, interviews, offers, saved roles and profile completion. Headline, city, skills, biography and saved résumé contribute 20 percentage points each. Application PDFs remain snapshots.
- Recruiters see open jobs, recent stage events and recruitment totals. The applicant list supports text, job and stage filters with a board view of the current page. Select a card to review the profile or make a confirmed decision. A stale browser form cannot silently replace a newer decision.
- Reports include current stage distributions and a per-opening CSV export. The export follows account visibility and escapes spreadsheet formula prefixes. Openings without submissions do not appear in the export.
- Administrators get a platform overview, filtered candidate and recruiter directories, company management, posting links, application activity and a themed Django administration area.
- Staff access to application details, reports and PDF downloads requires View application or Change application. Hiring decisions require Change application. Jobs, accounts and companies use separate permissions. Existing staff without those permissions may see fewer tools after upgrading. Superusers retain full access.
- The Oracle XE setup wizard defaults to XEPDB1. Explicit settings override the fallback. The test key and test passwords are generated per run. Private configuration and virtual environments are excluded from Git.

## Where to look

- portal/views.py and portal/insights.py handle scoped queries, aggregate metrics and export.
- portal/models.py adds permission helpers without changing database fields.
- portal/admin.py and portal/forms.py control record editing and validation.
- templates, static and portal/templatetags contain the interface.
- portal/tests.py and qa/browser.py cover service behavior and user interactions.
- Preview images in previews use disposable demo accounts.
