import json
from getpass import getpass
import secrets
from pathlib import Path
from datetime import datetime
import requests
from playwright.sync_api import sync_playwright, expect

BASE = 'http://localhost:8502'
OUT = Path('docs/browser_evaluation/final') / datetime.now().strftime('%Y%m%d_%H%M%S')
OUT.mkdir(parents=True, exist_ok=True)
email = f'qa-{secrets.token_hex(5)}@example.com'
password = secrets.token_urlsafe(24)
results = []
admin_email = input("Administrator email [admin@finsense.example]: ").strip() or "admin@finsense.example"
admin_password = getpass("Administrator password: ")
if not admin_password:
    raise SystemExit("Administrator password required.")

admin_auth = requests.post(
    "http://localhost:8000/api/v1/auth/login",
    json={
        "email": admin_email,
        "password": admin_password,
    },
    timeout=30,
)

if admin_auth.status_code != 200:
    raise SystemExit(
        "Administrator authentication failed. "
        "Verify your email and password."
    )

admin_token = admin_auth.json()["access_token"]

admin_identity = requests.get(
    "http://localhost:8000/api/v1/auth/me",
    headers={"Authorization": f"Bearer {admin_token}"},
    timeout=30,
)

admin_identity.raise_for_status()

if admin_identity.json().get("role") != "ADMIN":
    raise SystemExit("The supplied account is not an administrator.")

del admin_token, admin_auth, admin_identity

print("Administrator credentials verified.")

with sync_playwright() as p:
    browser = p.chromium.launch(headless=False, slow_mo=180)
    page = browser.new_page(viewport={'width': 1440, 'height': 1000})
    page.set_default_timeout(30000)
    def safe_screenshot(filename):
        try:
            if not page.is_closed():
                page.screenshot(
                    path=str(OUT / filename),
                    full_page=True,
                    timeout=10000,
                )
        except Exception:
            print("Screenshot unavailable.", flush=True)

    def step(name, fn):
        try:
            fn()
            expect(page.get_by_test_id('stException')).to_have_count(0)
            results.append({'test': name, 'status': 'PASS'})
            print('PASS:', name, flush=True)
            safe_screenshot(f'{len(results):02d}.png')
        except Exception as exc:
            results.append({'test': name, 'status': 'FAIL', 'error': str(exc).replace(password, '[redacted]').replace(admin_password, '[redacted]')})
            print('FAIL:', name, str(exc).replace(password, '[redacted]').replace(admin_password, '[redacted]'), flush=True)
            safe_screenshot(f'failure_{len(results):02d}.png')
    def nav(name):
        page.get_by_test_id('stSidebar').get_by_text(name, exact=True).click()
    def register():
        page.get_by_role('tab', name='Create Account', exact=True).click()
        panel = page.get_by_role('tabpanel').filter(visible=True)
        panel.get_by_label('Full name', exact=True).fill('FinSense QA User')
        panel.get_by_label('Email address', exact=True).fill(email)
        panel.get_by_label('Password', exact=True).fill(password)
        panel.get_by_label('Confirm password', exact=True).fill(password)
        panel.get_by_role('button', name='Create Account', exact=True).click()
        expect(page.get_by_text('Account created successfully. Open the Sign In tab to continue.', exact=True)).to_be_visible()
    def login(login_email=email, login_password=password):
        page.get_by_role('tab', name='Sign In', exact=True).click()
        panel = page.get_by_role('tabpanel').filter(visible=True)
        panel.get_by_label('Email address', exact=True).fill(login_email)
        panel.get_by_label('Password', exact=True).fill(login_password)
        panel.get_by_role('button', name='Sign In', exact=True).click()
        expect(page.get_by_role('heading', name='Financial Dashboard', exact=True)).to_be_visible(timeout=30000)
    def account():
        nav('Accounts')
        page.get_by_label('Account name', exact=True).fill('QA Savings')
        page.get_by_role('button', name='Create Account', exact=True).click()
        expect(page.get_by_text('Financial account created successfully.', exact=True)).to_be_visible()
    def statements():
        nav('Statements')
        page.get_by_text('Synthetic demo', exact=True).click()
        page.get_by_role('button', name='Process Statement', exact=True).click()
        expect(page.get_by_text('Statement processed successfully.', exact=True)).to_be_visible(timeout=120000)
        for label, value in [('Total Rows','18'),('Accepted Rows','14'),('Rejected Rows','4'),('Classified','12'),('Needs Review','2')]:
            metric = page.get_by_test_id('stMetric').filter(has=page.get_by_text(label, exact=True))
            expect(metric.get_by_test_id('stMetricValue')).to_have_text(value)
    def heading(text):
        expect(page.get_by_role('heading', name=text, exact=True)).to_be_visible(timeout=120000)
    def metric(label):
        return page.get_by_test_id('stMetric').filter(has=page.get_by_text(label, exact=True)).get_by_test_id('stMetricValue')
    def logout():
        page.get_by_role('button', name='Sign Out', exact=True).click()
        expect(page.get_by_role('tab', name='Sign In', exact=True)).to_be_visible()
    def duplicate():
        page.get_by_text('Synthetic demo', exact=True).click()
        page.get_by_role('button', name='Process Statement', exact=True).click()
        expect(page.get_by_text('This statement conflicts with an existing import. Duplicate files cannot be imported again.', exact=True)).to_be_visible(timeout=120000)
    def upload(ext):
        nav('Statements')
        page.get_by_text('Upload file', exact=True).click()
        page.locator('input[type=file]').set_input_files(str(Path('data/evaluation/statements') / ('sample_statement.' + ext)))
        page.get_by_role('button', name='Process Statement', exact=True).click()
        expect(page.get_by_text('Statement processed successfully.', exact=True)).to_be_visible(timeout=120000)
        expect(metric('Accepted Rows')).to_have_text('14')
        expect(metric('Rejected Rows')).to_have_text('4')
    def choose(label, option):
        combo = page.get_by_role(
            "combobox", name=label, exact=True
        )

        expect(combo).to_be_visible(timeout=30000)
        combo.scroll_into_view_if_needed()
        combo.click()

        candidate = page.get_by_role(
            "option", name=option, exact=True
        )

        try:
            candidate.click(timeout=3000)
        except Exception:
            combo.press("Escape")
            combo.click()
            combo.fill(option)

            try:
                candidate.click(timeout=3000)
            except Exception:
                combo.press("ArrowDown")
                combo.press("Enter")

        # Wait for Streamlit to finish replacing stale widgets.
        expect(combo).to_have_count(1, timeout=30000)
        expect(combo).to_be_visible(timeout=30000)
        expect(combo).to_have_value(option, timeout=30000)
    def review():
        nav('Transactions')
        heading('Transactions')
        choose('Classification status', 'Needs review')
        heading('Manual classification review')
        direction = metric('Direction').inner_text()
        choose('Correct category', 'Food & Dining' if direction == 'DEBIT' else 'Salary & Income')
        page.get_by_label('Review reason', exact=True).fill('Synthetic QA manual correction')
        page.get_by_role('button', name='Save Classification Review', exact=True).click()
        expect(page.get_by_text('Review saved:', exact=False)).to_be_visible()
    def history():
        choose('Classification status', 'Manually reviewed')
        heading('Classification review history')
        expect(page.get_by_text('No manual reviews recorded.', exact=True)).to_have_count(0)
        expect(metric('Matching Transactions')).to_have_text('1')
    def external():
        nav('AI Assistant')
        heading('AI Financial Assistant')
        consent = page.get_by_role(
            "checkbox",
            name="Allow external AI processing for this request"
        )

        expect(consent).to_be_visible()

        if not consent.is_checked():
            consent.focus()
            consent.press("Space")

        expect(consent).to_be_checked(timeout=10000)
        page.get_by_role('button', name='Ask Financial Assistant', exact=True).click()
        expect(metric('Response Source')).to_have_text('Grounded generative AI', timeout=120000)
        heading('Verified supporting facts')
    def usage():
        nav('Usage & Budget')
        heading('Daily provider activity')
        assert int(metric('Provider Attempts').inner_text().replace(',', '')) > 0
        heading('Daily token budget')
    def admin_global():
        nav('Admin')
        heading('Administration')
        heading('Application-wide GenAI monitoring')
        heading('Daily token budget')
        expect(metric('Daily Token Limit')).to_be_visible()
    def admin_health():
        page.get_by_text('System Health', exact=True).click()
        heading('Backend system health')
        expect(metric('Backend Status')).to_have_text('HEALTHY')
    def admin_models():
        page.get_by_text('Model Configuration', exact=True).click()
        heading('Deployed model configuration')
        expect(metric('Model Version')).to_have_text('2.0.0')
    try:
        response = requests.get('http://localhost:8000/api/v1/health', timeout=15)
        response.raise_for_status()
        print('Backend health:', response.json())
        page.goto(BASE)
        step('Registration', register)
        step('Login', login)
        step('Account creation', account)
        if any(r['status'] != 'PASS' for r in results):
            raise RuntimeError('Setup failed; remaining tests cannot run safely.')
        step('CSV upload', statements)
        step('Duplicate CSV prevention', duplicate)
        step('Manual transaction correction', review)
        if results[-1]["status"] == "PASS":
            step("Classification review history", history)
        else:
            results.append({
                "test": "Classification review history",
                "status": "SKIP",
                "reason": "Manual correction failed",
            })
            print("SKIP: Classification review history")
        step('Excel upload', lambda: upload('xlsx'))
        step('PDF upload', lambda: upload('pdf'))
        step('Live external GenAI', external)
        if results[-1]["status"] == "PASS":
            step("Personal token accounting", usage)
        else:
            results.append({
                "test": "Personal token accounting",
                "status": "SKIP",
                "reason": "External GenAI test failed",
            })
            print("SKIP: Personal token accounting")
        step('User logout', logout)
        step('Administrator login', lambda: login(admin_email, admin_password))
        admin_checks = [
            ("Global usage and budget", admin_global),
            ("Administrator system health", admin_health),
            ("Administrator model configuration", admin_models),
            ("Administrator logout", logout),
        ]

        admin_logged_in = results[-1]["status"] == "PASS"

        for name, function in admin_checks:
            if admin_logged_in and not page.is_closed():
                step(name, function)
            else:
                results.append({
                    "test": name,
                    "status": "SKIP",
                    "reason": "Administrator session unavailable",
                })
                print("SKIP:", name)
    finally:
        (OUT / 'report.json').write_text(json.dumps(results, indent=2), encoding='utf-8')
        print('Report:', OUT / 'report.json', flush=True)
        print('Passed:', sum(r['status']=='PASS' for r in results), '/', len(results), flush=True)
        browser.close()

if len(results) != 17 or any(r['status'] != 'PASS' for r in results):
    raise SystemExit(1)
