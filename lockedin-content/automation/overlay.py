import os
from typing import List

from PIL import Image, ImageDraw, ImageFont

from config import TEXT_COLOR, STROKE_COLOR, OVERLAY_DIR

SCALE          = 2
STROKE_SIZE    = 9.0
LETTER_SPACING = 0
FONT_PATH      = os.path.expanduser("~/Library/Fonts/Metropolis-SemiBold.ttf")

FONT_SHORT = 40
FONT_MED   = 34
FONT_LONG  = 28


def font_size_for(text: str) -> int:
    words = len(text.split())
    if words <= 4:  return FONT_SHORT
    if words <= 10: return FONT_MED
    return FONT_LONG


def load_font(size: int) -> ImageFont.FreeTypeFont:
    candidates = [
        FONT_PATH,
        "/System/Library/Fonts/SFNS.ttf",
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
        "/System/Library/Fonts/HelveticaNeue.ttc",
    ]
    for path in candidates:
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def char_width(font: ImageFont.FreeTypeFont, char: str) -> int:
    bbox = font.getbbox(char)
    return bbox[2] - bbox[0]


def measure(text: str, font: ImageFont.FreeTypeFont, spacing: float = 0) -> int:
    if not text:
        return 0
    total = sum(char_width(font, c) for c in text)
    total += spacing * (len(text) - 1)
    return int(total)


def wrap(text: str, font: ImageFont.FreeTypeFont, max_width: int, spacing: float = 0) -> List[str]:
    words = text.split()
    lines, current = [], ""
    for word in words:
        test = (current + " " + word).strip()
        if measure(test, font, spacing) <= max_width:
            current = test
        else:
            if current: lines.append(current)
            current = word
    if current: lines.append(current)
    return lines


def draw_stroked(draw, x: int, y: int, text: str, font, fill, stroke_px: int, stroke_fill, spacing: float):
    cx = float(x)
    chars = []
    for char in text:
        chars.append((round(cx), y, char))
        cx += char_width(font, char) + spacing

    for px, py, char in chars:
        draw.text((px, py), char, font=font, fill=stroke_fill, stroke_width=stroke_px, stroke_fill=stroke_fill)
    for px, py, char in chars:
        draw.text((px, py), char, font=font, fill=fill)


def burn_text(image_path: str, text: str, output_path: str) -> str:
    img = Image.open(image_path).convert("RGBA")
    width, height = img.size

    img  = img.resize((width * SCALE, height * SCALE), Image.LANCZOS)
    draw = ImageDraw.Draw(img)
    w, h = img.size

    base_size = round(font_size_for(text) * (width / 736))
    font_size = base_size * SCALE
    font      = load_font(font_size)
    spacing   = font_size * LETTER_SPACING / 100
    stroke_px = round(font_size * STROKE_SIZE / 100)
    lines     = wrap(text, font, int(w * 0.75), spacing)

    line_h  = int(font_size * 1.35)
    total_h = line_h * len(lines) - int(font_size * 0.35)
    y       = (h - total_h) // 2

    for line in lines:
        x = (w - measure(line, font, spacing)) // 2
        draw_stroked(draw, x, y, line, font, fill=TEXT_COLOR, stroke_px=stroke_px, stroke_fill=STROKE_COLOR, spacing=spacing)
        y += line_h

    img = img.resize((width, height), Image.LANCZOS)
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    img.convert("RGB").save(output_path, "JPEG", quality=97, subsampling=0)
    return output_path


def render_slides(account_id: str, photo_paths: List[str], slide_texts: List[str]) -> List[str]:
    os.makedirs(OVERLAY_DIR, exist_ok=True)
    output_paths = []
    for i, (photo_path, text) in enumerate(zip(photo_paths, slide_texts)):
        out = os.path.join(OVERLAY_DIR, f"{account_id}_slide{i+1}.jpg")
        burn_text(photo_path, text, out)
        output_paths.append(out)
    return output_paths
