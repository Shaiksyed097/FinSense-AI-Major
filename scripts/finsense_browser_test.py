import json
import secrets
from pathlib import Path
from datetime import datetime
import requests
from playwright.sync_api import sync_playwright, expect

BASE = 'http://localhost:8502'
OUT = Path('docs/browser_evaluation') / datetime.now().strftime('%Y%m%d_%H%M%S')
OUT.mkdir(parents=True, exist_ok=True)
email = f'qa-{secrets.token_hex(5)}@example.com'
password = secrets.token_urlsafe(24)
results = []

with sync_playwright() as p:
    browser = p.chromium.launch(headless=False, slow_mo=180)
    page = browser.new_page(viewport={'width': 1440, 'height': 1000})
    page.set_default_timeout(30000)
    def step(name, fn):
        try:
            fn()
            expect(page.get_by_test_id('stException')).to_have_count(0)
            results.append({'test': name, 'status': 'PASS'})
            print('PASS:', name, flush=True)
            page.screenshot(path=str(OUT / f'{len(results):02d}.png'), full_page=True)
        except Exception as exc:
            results.append({'test': name, 'status': 'FAIL', 'error': str(exc).replace(password, '[redacted]')})
            print('FAIL:', name, str(exc).replace(password, '[redacted]'), flush=True)
            page.screenshot(path=str(OUT / 'failure.png'), full_page=True)
            raise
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
    def login():
        page.get_by_role('tab', name='Sign In', exact=True).click()
        panel = page.get_by_role('tabpanel').filter(visible=True)
        panel.get_by_label('Email address', exact=True).fill(email)
        panel.get_by_label('Password', exact=True).fill(password)
        panel.get_by_role('button', name='Sign In', exact=True).click()
        expect(page.get_by_role('heading', name='Financial Dashboard', exact=True)).to_be_visible()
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
    def dashboard():
        nav('Dashboard')
        expect(page.get_by_role('heading', name='Financial Dashboard', exact=True)).to_be_visible()
        expect(page.get_by_test_id('stPlotlyChart').first).to_be_visible(timeout=60000)
    def visit(name):
        nav(name)
        expect(page.get_by_role('heading', level=1)).to_contain_text({'NLP Lab': 'NLP', 'AI Assistant': 'AI Financial Assistant'}.get(name, name), timeout=30000)
    def logout():
        page.get_by_role('button', name='Sign Out', exact=True).click()
        expect(page.get_by_role('tab', name='Sign In', exact=True)).to_be_visible()
    try:
        response = requests.get('http://localhost:8000/api/v1/health', timeout=15)
        response.raise_for_status()
        print('Backend health:', response.json())
        page.goto(BASE)
        step('Registration', register)
        step('Login', login)
        step('Account creation', account)
        step('Synthetic statement and row counts', statements)
        step('Dashboard chart', dashboard)
        for name in ['Transactions', 'NLP Lab', 'Analytics', 'AI Assistant', 'Model Evaluation', 'Usage & Budget']:
            step('Navigation: ' + name, lambda n=name: visit(n))
        step('Admin navigation hidden', lambda: expect(page.get_by_test_id('stSidebar').get_by_text('Admin', exact=True)).to_have_count(0))
        step('Logout', logout)
    finally:
        (OUT / 'report.json').write_text(json.dumps(results, indent=2), encoding='utf-8')
        print('Report:', OUT / 'report.json', flush=True)
        print('Passed:', sum(r['status']=='PASS' for r in results), '/', len(results), flush=True)
        browser.close()
