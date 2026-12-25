"""Launch the local app and reuse an existing dashboard when possible."""
import sys
import subprocess
import time
import urllib.request
import webbrowser
from pathlib import Path

URL = "http://127.0.0.1:8765/"
def ready():
    try:
        with urllib.request.urlopen(URL,timeout=1) as reply:
            return b"<title>Format Scout</title>" in reply.read(2048)
    except OSError:
        return False

if __name__ == "__main__":
    if ready():
        webbrowser.open(URL)
    else:
        server = subprocess.Popen([sys.executable, str(Path(__file__).with_name("app.py"))])
        try:
            for _ in range(40):
                if server.poll() is not None:
                    sys.exit(server.returncode)
                if ready():
                    webbrowser.open(URL)
                    break
                time.sleep(.15)
            sys.exit(server.wait())
        except KeyboardInterrupt:
            if server.poll() is None:
                server.terminate()
