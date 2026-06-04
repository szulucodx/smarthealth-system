from app import app, init_db
import os
import webbrowser
import threading


def open_in_chrome(url: str) -> bool:
    # Allow overriding the chrome executable path via env var
    chrome_path = os.environ.get('CHROME_PATH')
    if not chrome_path:
        chrome_path = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
        if not os.path.exists(chrome_path):
            chrome_path = r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"

    try:
        if chrome_path and os.path.exists(chrome_path):
            webbrowser.register('chrome', None, webbrowser.BackgroundBrowser(chrome_path))
            webbrowser.get('chrome').open(url)
            return True
    except Exception:
        pass

    # Do not fall back to system default browser (often Edge).
    return False


def auto_open_enabled() -> bool:
    # Default to on; set SMARTHEALTH_AUTO_OPEN=0 to disable automatic Chrome open.
    return os.environ.get('SMARTHEALTH_AUTO_OPEN', '1').lower() in ('1', 'true', 'yes')


if __name__ == '__main__':
    init_db()
    url = 'http://127.0.0.1:5000/admin'
    # Open Chrome automatically unless explicitly disabled.
    if auto_open_enabled():
        threading.Timer(1.2, lambda: open_in_chrome(url)).start()
    app.run(debug=True)
