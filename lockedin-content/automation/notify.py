import json
import time

import requests

from config import BOT_TOKEN, CHAT_ID, HASHTAGS

tg_url = f"https://api.telegram.org/bot{BOT_TOKEN}"

MAX_REDOS = 3


def send_text(text: str):
    requests.post(f"{tg_url}/sendMessage", data={"chat_id": CHAT_ID, "text": text}, timeout=10)


def send_photo_album(photo_paths: list, caption: str):
    media = []
    files = {}
    for i, path in enumerate(photo_paths):
        key = f"photo{i}"
        media.append({"type": "document", "media": f"attach://{key}", "caption": caption if i == 0 else ""})
        files[key] = open(path, "rb")
    try:
        resp = requests.post(
            f"{tg_url}/sendMediaGroup",
            data={"chat_id": CHAT_ID, "media": json.dumps(media)},
            files=files,
            timeout=180,
        )
        result = resp.json()
    finally:
        for f in files.values(): f.close()
    if not result.get("ok"):
        raise RuntimeError(f"Telegram API error: {result.get('description', result)}")
    return result


def build_caption(content: dict) -> str:
    username  = content.get("username", content["account_id"])
    fmt       = content.get("format", "")
    caption   = content.get("caption", "")
    audio     = content.get("audio_mood", "dark sparse piano")
    parts = [
        "==============================",
        f"@{username} — ===[{fmt}]===",
        caption,
        HASHTAGS,
        f"🎵 {audio}",
        "==============================",
    ]
    text = "\n".join(p for p in parts if p)
    return text[:1020] + "..." if len(text) > 1024 else text


def latest_offset() -> int:
    try:
        r = requests.get(f"{tg_url}/getUpdates", params={"timeout": 0, "limit": 100}, timeout=5).json()
        updates = r.get("result", [])
        if updates:
            return updates[-1]["update_id"] + 1
    except Exception:
        pass
    return 0


def ack_button(cq_id: str):
    try:
        requests.post(f"{tg_url}/answerCallbackQuery", data={"callback_query_id": cq_id}, timeout=5)
    except Exception:
        pass


def check_command(offset: int) -> tuple:
    try:
        r = requests.get(
            f"{tg_url}/getUpdates",
            params={"timeout": 0, "limit": 10, "offset": offset, "allowed_updates": ["message"]},
            timeout=5,
        ).json()
        for update in r.get("result", []):
            new_offset = update["update_id"] + 1
            text = update.get("message", {}).get("text", "").strip().lower()
            if text.startswith("/stats"):
                return "stats", new_offset
            offset = new_offset
    except Exception:
        pass
    return None, offset


def edit_preview(message_id: int, text: str):
    try:
        requests.post(
            f"{tg_url}/editMessageText",
            json={"chat_id": CHAT_ID, "message_id": message_id, "text": text},
            timeout=5,
        )
    except Exception:
        pass


def send_preview(content: dict, attempt: int = 1) -> tuple:
    offset   = latest_offset()
    username = content.get("username", content["account_id"])
    slides   = content.get("slides", [])
    div      = "-" * 28

    text = (
        f"@{username} — [{content.get('format', '')}]\n"
        f"{content.get('title', '')}\n"
        f"{div}\n"
        f"{chr(10).join(f'S{i+1}: {s}' for i, s in enumerate(slides))}\n"
        f"{div}\n"
        f"🎵 {content.get('audio_mood', '')}"
    )

    if attempt - 1 < MAX_REDOS:
        buttons = [
            {"text": "✅ Send", "callback_data": "send"},
            {"text": "🔄 Redo", "callback_data": "redo"},
            {"text": "⏭ Skip", "callback_data": "skip"},
        ]
    else:
        buttons = [
            {"text": "✅ Send", "callback_data": "send"},
            {"text": "⏭ Skip", "callback_data": "skip"},
        ]

    try:
        r = requests.post(
            f"{tg_url}/sendMessage",
            json={"chat_id": CHAT_ID, "text": text, "reply_markup": {"inline_keyboard": [buttons]}},
            timeout=10,
        ).json()
        if r.get("ok"):
            return r["result"]["message_id"], offset
    except Exception as e:
        print(f"  Preview send failed: {e}")

    return None, offset


def wait_for_decision(message_id: int, offset: int, timeout: int = 600) -> str:
    if message_id is None:
        return "send"

    deadline       = time.time() + timeout
    current_offset = offset

    while time.time() < deadline:
        remaining    = int(deadline - time.time())
        poll_timeout = min(30, remaining)
        if poll_timeout <= 0:
            break

        try:
            r = requests.get(
                f"{tg_url}/getUpdates",
                params={"timeout": poll_timeout, "offset": current_offset, "allowed_updates": ["callback_query"]},
                timeout=poll_timeout + 5,
            ).json()
        except Exception:
            time.sleep(2)
            continue

        for update in r.get("result", []):
            current_offset = update["update_id"] + 1
            cq = update.get("callback_query")
            if not cq:
                continue
            if cq.get("message", {}).get("message_id") != message_id:
                continue
            ack_button(cq["id"])
            return cq.get("data", "send")

    print("  ⏰ No response in 10min — auto-sending.")
    return "send"
