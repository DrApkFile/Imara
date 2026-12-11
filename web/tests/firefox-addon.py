"""Check an Adena XPI in a fresh Firefox profile; never copies wallet data.

Requires selenium. Set ADENA_XPI to a code-only extension package. This test
reads GetAccount only; it never creates/imports a wallet or requests a signature.
"""
import json
import os
import tempfile
import time
from pathlib import Path

from selenium import webdriver
from selenium.webdriver.firefox.options import Options
from selenium.webdriver.firefox.service import Service

addon = Path(os.environ['ADENA_XPI']).resolve(strict=True)
base = os.environ.get('IMARA_WEB_URL', 'https://imara-omega.vercel.app')
output = Path(os.environ.get('IMARA_CHECK_OUTPUT', '../evidence/web/firefox-addon-check.json'))
options = Options()
options.add_argument('-headless')
options.set_preference('devtools.console.stdout.content', True)
if os.environ.get('FIREFOX_BINARY'):
    options.binary_location = os.environ['FIREFOX_BINARY']
with tempfile.TemporaryDirectory(prefix='imara-addon-qa-') as temporary:
    log = Path(temporary) / 'driver.log'
    driver = webdriver.Firefox(options=options, service=Service(log_output=str(log)))
    try:
        driver.set_page_load_timeout(60)
        driver.install_addon(str(addon), temporary=True)
        driver.get(base + '/borrow')
        result = {'browser': driver.capabilities.get('browserVersion'),
                  'url': driver.current_url, 'freshProfile': True,
                  'copiedWalletData': False, 'broadcasts': 0}
        for _ in range(20):
            provider = driver.execute_script('return {provider: typeof window.adena, methods: window.adena ? Object.keys(window.adena) : []}')
            if provider['provider'] != 'undefined':
                break
            time.sleep(1)
        result.update(provider)
        if provider['provider'] != 'undefined':
            driver.set_script_timeout(20)
            result['accountRead'] = driver.execute_async_script('const done=arguments[0]; window.adena.GetAccount().then(done).catch(error=>done({message:String(error)}));')
    finally:
        driver.quit()
    result['extensionStartupErrors'] = [line for line in log.read_text().splitlines()
                                         if 'moz-extension://' in line and ('EvalError' in line or 'TypeError' in line)]
    output.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result, indent=2))
    if result['provider'] == 'undefined':
        raise SystemExit('FAIL: the extension did not inject its provider; see the recorded startup errors')
