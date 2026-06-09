import sys
import json
import os
import tempfile
import requests
from PIL import Image, ImageDraw, ImageFont
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.environ["BOT_TOKEN"]
CHAT_ID   = os.environ["CHAT_ID"]
tg_url    = f"https://api.telegram.org/bot{BOT_TOKEN}"

BASE_DIR    = os.path.dirname(os.path.abspath(__file__))
INBOX_DIR   = os.environ.get("INBOX_DIR",   os.path.join(BASE_DIR, "inbox"))
OVERLAY_DIR = os.environ.get("OVERLAY_DIR", os.path.join(BASE_DIR, "overlays"))

def _find_font() -> str | None:
    candidates = [
        os.path.expanduser("~/Library/Fonts/Metropolis-SemiBold.ttf"),
        os.path.join(BASE_DIR, "Metropolis-SemiBold.ttf"),
        "/System/Library/Fonts/SFNS.ttf",
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
        "/System/Library/Fonts/HelveticaNeue.ttc",
    ]
    for p in candidates:
        if os.path.exists(p):
            return p
    return None

FONT_PATH      = _find_font()
PHOTOS_PER_RUN = 4
HASHTAGS       = "#motivasi #disiplin #mindset #selfimprovement #fyp #kaya #lockedin"

SCALE        = 2
STROKE_SIZE  = 9.0
TEXT_COLOR   = (255, 255, 255)
STROKE_COLOR = (0, 0, 0)


def font_size_for(text):
    words = len(text.split())
    if words <= 4:  return 40
    if words <= 10: return 34
    return 28


def load_font(size):
    if FONT_PATH and os.path.exists(FONT_PATH):
        return ImageFont.truetype(FONT_PATH, size)
    return ImageFont.load_default()


def char_width(font, char):
    bbox = font.getbbox(char)
    return bbox[2] - bbox[0]


def measure(text, font):
    return sum(char_width(font, c) for c in text)


def wrap(text, font, max_width):
    words = text.split()
    lines, current = [], ""
    for word in words:
        test = (current + " " + word).strip()
        if measure(test, font) <= max_width:
            current = test
        else:
            if current: lines.append(current)
            current = word
    if current: lines.append(current)
    return lines


def burn_text(image_path, text, output_path):
    img = Image.open(image_path).convert("RGBA")
    width, height = img.size
    img  = img.resize((width * SCALE, height * SCALE), Image.LANCZOS)
    draw = ImageDraw.Draw(img)
    w, h = img.size

    base_size = round(font_size_for(text) * (width / 736))
    font_size = base_size * SCALE
    font      = load_font(font_size)
    stroke_px = round(font_size * STROKE_SIZE / 100)
    lines     = wrap(text, font, int(w * 0.75))

    line_h  = int(font_size * 1.35)
    total_h = line_h * len(lines) - int(font_size * 0.35)
    y       = (h - total_h) // 2

    for line in lines:
        x  = (w - measure(line, font)) // 2
        cx = float(x)
        chars = []
        for char in line:
            chars.append((round(cx), y, char))
            cx += char_width(font, char)
        for px, py, char in chars:
            draw.text((px, py), char, font=font, fill=STROKE_COLOR, stroke_width=stroke_px, stroke_fill=STROKE_COLOR)
        for px, py, char in chars:
            draw.text((px, py), char, font=font, fill=TEXT_COLOR)
        y += line_h

    img = img.resize((width, height), Image.LANCZOS)
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    img.convert("RGB").save(output_path, "JPEG", quality=97, subsampling=0)
    return output_path


def send_album(photo_paths, caption):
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
        raise RuntimeError(f"Telegram error: {result.get('description', result)}")


def build_caption(content):
    slides_text = "\n".join(f"S{i+1}: {s}" for i, s in enumerate(content.get("slides", [])))
    parts = [
        "==============================",
        f"@{content.get('username', '')} — [{content.get('format', '')}]",
        content.get("title", ""),
        "------------------------------",
        slides_text,
        "------------------------------",
        content.get("caption", ""),
        HASHTAGS,
        f"🎵 {content.get('audio_mood', '')}",
        "==============================",
    ]
    return "\n".join(p for p in parts if p)[:1024]


def main():
    account_id = sys.argv[1]
    content_path = os.path.join(tempfile.gettempdir(), f"content_{account_id}.json")
    with open(content_path) as f:
        content = json.load(f)

    inbox  = os.path.join(INBOX_DIR, account_id)
    photos = sorted([
        os.path.join(inbox, f) for f in os.listdir(inbox)
        if f.lower().endswith((".jpg", ".jpeg", ".png", ".webp", ".heic"))
    ])[:PHOTOS_PER_RUN]

    if len(photos) < PHOTOS_PER_RUN:
        print(json.dumps({"status": "error", "message": f"Not enough photos: {len(photos)}"}))
        sys.exit(1)

    os.makedirs(OVERLAY_DIR, exist_ok=True)
    rendered = []
    for i, (photo, text) in enumerate(zip(photos, content["slides"])):
        out = os.path.join(OVERLAY_DIR, f"{account_id}_slide{i+1}.jpg")
        burn_text(photo, text, out)
        rendered.append(out)

    send_album(rendered, build_caption(content))

    for p in photos:
        os.remove(p)

    print(json.dumps({"status": "ok", "account": account_id, "username": content.get("username")}))


if __name__ == "__main__":
    main()
