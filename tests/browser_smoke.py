"""Optional browser smoke test (requires Playwright + Chromium, not needed to run the app)."""
from pathlib import Path
import os
import sys
import tempfile
import threading
import shutil
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from server import make_server
from playwright.sync_api import sync_playwright, expect

def main():
    root=Path(__file__).resolve().parents[1]
    with tempfile.TemporaryDirectory() as tmp:
        server=make_server(0,Path(tmp)/'browser.db')
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        url='http://127.0.0.1:'+str(server.server_port)
        try:
            with sync_playwright() as pw:
                path=os.environ.get('CHROMIUM_PATH') or shutil.which('chromium')
                launch={'headless':True}
                if path:launch['executable_path']=path
                browser=pw.chromium.launch(**launch)
                page=browser.new_page(viewport={'width':1440,'height':960},accept_downloads=True)
                errors=[];page.on('pageerror',lambda error:errors.append(str(error)))
                page.goto(url);expect(page.get_by_role('heading',name='Welcome back')).to_be_visible()
                if os.environ.get('SCREENSHOT_DIR'):page.screenshot(path=Path(os.environ['SCREENSHOT_DIR'])/'login.png')
                page.get_by_role('button',name='Try the demo workspace').click()
                expect(page.get_by_role('heading',name='Hello, Demo!')).to_be_visible()
                if os.environ.get('SCREENSHOT_DIR'):page.screenshot(path=Path(os.environ['SCREENSHOT_DIR'])/'dashboard.png')
                page.get_by_role('button',name='Try a sample resume').click()
                expect(page.locator('#resume-text')).to_have_value((root/'demo'/'sample_resume.txt').read_text())
                page.locator('#analyze-btn').click()
                expect(page.get_by_role('heading',name='Analysis results')).to_be_visible()
                expect(page.get_by_text('Matched skills (5)')).to_be_visible()
                expect(page.get_by_text('Skills to learn (3)')).to_be_visible()
                if os.environ.get('SCREENSHOT_DIR'):page.screenshot(path=Path(os.environ['SCREENSHOT_DIR'])/'results.png',full_page=True)
                with page.expect_download() as d:page.get_by_role('link',name='Download PDF report').click()
                assert d.value.path().read_bytes().startswith(b'%PDF')
                page.get_by_role('button',name='Practise interview').click()
                expect(page.locator('.question-text')).to_have_text('How would you make a webpage responsive?')
                page.locator('#answer').fill('Use the viewport meta tag, media queries, CSS flexbox and grid to adapt the layout.')
                page.get_by_role('button',name='Get feedback').click()
                expect(page.get_by_text('Practice feedback',exact=False)).to_be_visible()
                page.get_by_role('button',name='Next question').click()
                expect(page.locator('.question-text')).to_have_text('Explain how React state differs from props.')
                page.get_by_role('button',name='History',exact=True).click()
                expect(page.get_by_text('1 saved analyses')).to_be_visible()
                expect(page.get_by_text('1 saved answers')).to_be_visible()
                page.get_by_role('button',name='View',exact=True).click()
                expect(page.get_by_role('heading',name='Analysis results')).to_be_visible()
                page.get_by_role('button',name='Clear',exact=True).click()
                page.locator('#resume-file').set_input_files(str(root/'demo'/'sample_resume.txt'))
                expect(page.locator('#resume-text')).to_have_value((root/'demo'/'sample_resume.txt').read_text())
                page.locator('#role-select').select_option('custom')
                page.locator('#job-title').fill('Custom Python Intern')
                page.locator('#job-description').fill('Looking for a Python developer with SQL and Docker skills.')
                page.locator('#analyze-btn').click()
                expect(page.get_by_text('Custom Python Intern',exact=False).first).to_be_visible()
                expect(page.get_by_text('Skills to learn (1)')).to_be_visible()
                page.get_by_role('button',name='History',exact=True).click()
                expect(page.get_by_text('2 saved analyses')).to_be_visible()
                page.on('dialog',lambda dialog:dialog.accept())
                page.get_by_role('button',name='Delete',exact=True).first.click()
                expect(page.get_by_text('1 saved analyses')).to_be_visible()
                page.reload();expect(page.get_by_role('heading',name='Hello, Demo!')).to_be_visible()
                page.get_by_role('button',name='Sign out').click()
                expect(page.get_by_role('heading',name='Welcome back')).to_be_visible()
                page.get_by_role('button',name='Create account').click()
                page.locator('#name').fill('Viva Student')
                page.locator('#email').fill('viva@example.com')
                page.locator('#password').fill('TestPass123')
                page.get_by_role('button',name='Create account',exact=True).click()
                expect(page.get_by_role('heading',name='Hello, Viva!')).to_be_visible()
                page.get_by_role('button',name='Sign out').click()
                page.locator('#email').fill('viva@example.com')
                page.locator('#password').fill('TestPass123')
                page.get_by_role('button',name='Sign in',exact=True).click()
                expect(page.get_by_role('heading',name='Hello, Viva!')).to_be_visible()
                page.set_viewport_size({'width':390,'height':844})
                page.get_by_role('button',name='Resume analysis',exact=True).click()
                expect(page.locator('#resume-text')).to_be_visible()
                assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth'), 'Horizontal overflow on mobile'
                assert not errors,errors
                browser.close()
                print('Browser smoke test passed: demo, analysis, PDF, interview, history, delete, upload, custom role, register, login, persistence and mobile layout.')
        finally:server.shutdown();server.server_close();thread.join()
if __name__=='__main__':main()
