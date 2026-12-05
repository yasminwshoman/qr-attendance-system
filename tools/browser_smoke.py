"""Optional browser QA: requires Selenium + Chrome, not an app dependency.

Uses a temporary seeded database and an ephemeral localhost server. Does not
touch development data. Run from the repository root after installing Selenium
in a separate QA environment alongside requirements.txt.
"""
from services.clock import FakeClock
from services.demo_service import seed_demo
from database import init_db, get_db
from app import create_app
from werkzeug.serving import make_server, WSGIRequestHandler
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.common.by import By
from selenium import webdriver
from pathlib import Path
from datetime import datetime, timezone
import sys
import tempfile
from threading import Thread

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def main():
    with tempfile.TemporaryDirectory() as temporary:
        clock = FakeClock(datetime.now(timezone.utc))
        app = create_app({'TESTING': True,
                          'SECRET_KEY': 'browser-smoke-only',
                          'DATABASE': str(Path(temporary) / 'browser.db'),
                          'CLOCK': clock})
        with app.app_context():
            init_db()
            seed_demo(get_db(), app.extensions['clock'], 'CampusDemo123!')

        class QuietHandler(WSGIRequestHandler):
            def log_request(self, *args, **kwargs):
                pass
        server = make_server(
            '127.0.0.1',
            0,
            app,
            threaded=True,
            request_handler=QuietHandler)
        worker = Thread(target=server.serve_forever, daemon=True)
        worker.start()
        base = f'http://127.0.0.1:{server.server_port}'
        options = webdriver.ChromeOptions()
        options.add_argument('--headless=new')
        options.add_argument('--window-size=1440,1100')
        options.add_argument('--disable-gpu')
        options.add_argument('--log-level=3')
        options.set_capability('goog:loggingPrefs', {'browser': 'ALL'})
        browser = None
        try:
            browser = webdriver.Chrome(options=options)
            wait = WebDriverWait(browser, 15)

            def login(email):
                browser.get(base + '/login')
                browser.find_element(By.ID, 'email').send_keys(email)
                browser.find_element(
                    By.ID, 'password').send_keys('CampusDemo123!')
                browser.find_element(
                    By.CSS_SELECTOR, 'button.btn-primary').click()
                wait.until(EC.url_contains('/' + email.split('@')[0] + '/'))

            def no_overflow():
                assert browser.execute_script(
                    'return document.documentElement.scrollWidth <= window.innerWidth + 1'), 'Horizontal page overflow'
            browser.get(base)
            assert 'Less paperwork.' in browser.find_element(
                By.TAG_NAME, 'h1').text
            no_overflow()
            login('admin@university.edu')
            browser.find_element(
                By.CSS_SELECTOR,
                'button[data-bs-target="#course-modal"]').click()
            wait.until(
                EC.visibility_of_element_located(
                    (By.ID, 'course-modal')))
            browser.find_element(By.ID, 'course_code').send_keys('QA101')
            browser.find_element(By.ID, 'name').send_keys('Browser QA Course')
            browser.find_element(By.ID, 'semester').send_keys('Fall QA')
            browser.find_element(By.CSS_SELECTOR,
                                 '#instructor_id option[value="2"]').click()
            browser.find_element(By.CSS_SELECTOR,
                                 '#course-modal button.btn-primary').click()
            wait.until(EC.url_contains('/courses/'))
            assert 'Browser QA Course' in browser.find_element(
                By.TAG_NAME, 'h1').text
            login('instructor@university.edu')
            browser.get(base + '/courses/1')
            browser.find_element(By.CSS_SELECTOR,
                                 'form[action$="/sessions"] button').click()
            wait.until(EC.visibility_of_element_located((By.ID, 'qr-image')))
            wait.until(
                lambda d: d.find_element(
                    By.ID,
                    'current-token').get_attribute('value'))
            # data from the DOM is initially hidden in <details>, but retains
            # its value.
            token = browser.find_element(
                By.ID, 'current-token').get_attribute('value')
            clock.advance(30)
            wait.until(lambda d: d.find_element(
                By.ID, 'current-token').get_attribute('value') not in ('', token))
            token = browser.find_element(
                By.ID, 'current-token').get_attribute('value')
            image_data = browser.find_element(
                By.ID, 'qr-image').get_attribute('src')
            session_url = browser.current_url
            assert browser.find_element(
                By.ID, 'session-status').text == '● Check-in open'
            no_overflow()
            login('student@university.edu')
            browser.get(base + '/student/scan')
            # Decode the actual generated SVG through canvas PNG and bundled
            # decoder.
            result = browser.execute_async_script('''
                const source=arguments[0], done=arguments[arguments.length-1];
                const image=new Image(); image.onload=()=>{
                  const canvas=document.createElement('canvas'); canvas.width=800; canvas.height=800;
                  const ctx=canvas.getContext('2d');
                  ctx.fillStyle='white';
                  ctx.fillRect(0,0,800,800);
                  ctx.drawImage(image,0,0,800,800);
                  canvas.toBlob(async blob=>{
                    const reader=new Html5Qrcode('reader');
                    try {
                      done({token:await reader.scanFile(
                        new File([blob],'attendance.png',{type:'image/png'}),false)});
                    }
                    catch(error){ done({error:String(error)}); }
                    finally { reader.clear(); }
                  },'image/png');
                }; image.onerror=()=>done({error:'SVG load failed'}); image.src=source;
            ''', image_data)
            assert result.get('token') == token, result
            browser.find_element(By.ID, 'token').send_keys(result['token'])
            browser.find_element(By.CSS_SELECTOR, '#token-form button').click()
            wait.until(
                EC.text_to_be_present_in_element(
                    (By.ID, 'scan-result'), 'Attendance marked successfully.'))
            browser.find_element(By.CSS_SELECTOR, '#token-form button').click()
            wait.until(
                EC.text_to_be_present_in_element(
                    (By.ID, 'scan-result'), 'Already marked present.'))
            browser.set_window_size(390, 844)
            for path in (
                '/',
                '/student/',
                '/student/scan',
                '/student/history',
                    '/courses/1'):
                browser.get(base + path)
                no_overflow()
            browser.set_window_size(1440, 1100)
            login('instructor@university.edu')
            browser.get(session_url)
            wait.until(
                EC.text_to_be_present_in_element(
                    (By.ID, 'present-count'), '1'))
            browser.find_element(By.ID, 'close-button').click()
            wait.until(EC.alert_is_present()).accept()
            wait.until(EC.text_to_be_present_in_element(
                (By.ID, 'session-status'), 'Session closed'))
            browser.get(session_url + '/corrections')
            browser.find_element(
                By.CSS_SELECTOR,
                '#student_id option[value="3"]').click()
            browser.find_element(
                By.CSS_SELECTOR,
                '#status option[value="absent"]').click()
            browser.find_element(By.ID, 'reason').send_keys(
                'Browser QA correction')
            browser.find_element(
                By.CSS_SELECTOR,
                'form button.btn-primary').click()
            wait.until(
                EC.presence_of_element_located(
                    (By.CSS_SELECTOR, '.audit')))
            assert 'Browser QA correction' in browser.find_element(
                By.CSS_SELECTOR, '.audit').text
            browser.get(base + '/courses/1/report')
            no_overflow()
            browser.set_window_size(390, 844)
            no_overflow()
            browser.set_window_size(1440, 1100)
            login('student@university.edu')
            artifacts = Path(__file__).resolve().parents[1] / 'dist' / 'qa'
            artifacts.mkdir(parents=True, exist_ok=True)
            browser.save_screenshot(str(artifacts / 'student-dashboard.png'))
            severe = [entry for entry in browser.get_log('browser') if entry['level'] == 'SEVERE'
                      and 'favicon.ico' not in entry['message']
                      and not (entry['source'] == 'network'
                               and '/student/scan' in entry['message']
                               and '409' in entry['message'])]
            assert not severe, severe
            print(
                'PASS: browser login, Bootstrap modal/course creation, '
                'QR rendering/rotation and actual image decoding, '
                'AJAX check-in/duplicate, live polling, close, '
                'correction audit, report, mobile overflow, and console checks.'
            )
            print('Physical camera permissions and hardware remain a manual check.')
        except Exception:
            if browser:
                print('Browser console:', browser.get_log('browser'))
                artifacts = Path(__file__).resolve().parents[1] / 'dist' / 'qa'
                artifacts.mkdir(parents=True, exist_ok=True)
                browser.save_screenshot(str(artifacts / 'browser-failure.png'))
            raise
        finally:
            if browser:
                browser.quit()
            server.shutdown()
            server.server_close()
            worker.join(timeout=5)


if __name__ == '__main__':
    main()
