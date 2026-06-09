import base64
import json
import os
import threading
import time
import urllib.request
from http.server import HTTPServer, BaseHTTPRequestHandler
from dotenv import load_dotenv

load_dotenv()

BASE_DIR  = os.path.dirname(os.path.abspath(__file__))
INBOX_DIR = os.environ.get("INBOX_DIR", os.path.join(BASE_DIR, "inbox"))
ACCOUNTS  = ["account1", "account2"]
PORT      = 5555
BOT_TOKEN = os.environ["BOT_TOKEN"]
CHAT_ID   = os.environ["CHAT_ID"]
tg_url    = f"https://api.telegram.org/bot{BOT_TOKEN}"


def send_message(text):
    try:
        data = json.dumps({"chat_id": CHAT_ID, "text": text}).encode()
        req  = urllib.request.Request(
            f"{tg_url}/sendMessage",
            data=data,
            headers={"Content-Type": "application/json"},
        )
        urllib.request.urlopen(req, timeout=10)
    except Exception as e:
        print(f"[tg] {e}")


def get_updates(offset):
    try:
        url = f"{tg_url}/getUpdates?timeout=20&offset={offset}&allowed_updates=[\"message\"]"
        with urllib.request.urlopen(urllib.request.Request(url), timeout=25) as r:
            return json.loads(r.read())
    except Exception:
        return {"result": []}


def count_photos():
    result = {}
    for acc in ACCOUNTS:
        folder = os.path.join(INBOX_DIR, acc)
        result[acc] = len([
            f for f in os.listdir(folder)
            if f.lower().endswith((".jpg", ".jpeg", ".png"))
        ]) if os.path.exists(folder) else 0
    return result


def telegram_bot():
    offset = 0
    print("[bot] started")
    while True:
        try:
            data = get_updates(offset)
            for update in data.get("result", []):
                offset = update["update_id"] + 1
                text   = update.get("message", {}).get("text", "").strip().lower()
                if text.startswith("/status"):
                    counts = count_photos()
                    send_message(
                        f"📸 Inbox\n"
                        f"account1 (@lockedzn): {counts['account1']} photos (~{counts['account1']//4} runs)\n"
                        f"account2 (@lockedunit): {counts['account2']} photos (~{counts['account2']//4} runs)"
                    )
        except Exception as e:
            print(f"[bot] {e}")
            time.sleep(5)


def least_full_account():
    counts = count_photos()
    return min(counts, key=counts.get)


class Handler(BaseHTTPRequestHandler):

    def do_GET(self):
        if self.path == "/status":
            body = json.dumps(count_photos(), indent=2).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.set_cors()
            self.end_headers()
            self.wfile.write(body)
        else:
            self.send_response(404)
            self.end_headers()

    def do_OPTIONS(self):
        self.send_response(200)
        self.set_cors()
        self.end_headers()

    def do_POST(self):
        if not self.path.startswith("/upload"):
            self.send_response(404)
            self.end_headers()
            return

        length   = int(self.headers.get("Content-Length", 0))
        body     = self.rfile.read(length)

        try:
            data     = json.loads(body)
            filename = data.get("filename") or f"LI_{int(time.time()*1000)}.jpg"
            imgbytes = base64.b64decode(data.get("data", ""))

            if len(imgbytes) < 5000:
                raise ValueError(f"file too small ({len(imgbytes)} bytes)")

            account  = least_full_account()
            dest     = os.path.join(INBOX_DIR, account)
            os.makedirs(dest, exist_ok=True)

            with open(os.path.join(dest, filename), "wb") as f:
                f.write(imgbytes)

            print(f"[+] {account} ← {filename} ({len(imgbytes)//1024}KB)")
            self.respond(200, {"ok": True, "account": account, "file": filename})

        except Exception as e:
            print(f"[!] {e}")
            self.respond(500, {"ok": False, "error": str(e)})

    def respond(self, code, data):
        body = json.dumps(data).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.set_cors()
        self.end_headers()
        self.wfile.write(body)

    def set_cors(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "POST, OPTIONS, GET")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")

    def log_message(self, fmt, *args):
        pass


if __name__ == "__main__":
    os.makedirs(os.path.join(INBOX_DIR, "account1"), exist_ok=True)
    os.makedirs(os.path.join(INBOX_DIR, "account2"), exist_ok=True)

    threading.Thread(target=telegram_bot, daemon=True).start()

    print(f"Inbox server on port {PORT}")
    HTTPServer(("0.0.0.0", PORT), Handler).serve_forever()
