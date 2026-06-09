import json
import os
import random
import shutil
from datetime import datetime
from typing import Dict, List

from config import (
    ACCOUNTS, BASE_DIR, INBOX_DIR,
    OVERLAY_DIR, STATE_FILE, PHOTOS_PER_ACCOUNT,
)
from content import generate_for_account, pick_format, load_rotation, reset_run_state
from overlay import render_slides
from notify import (
    send_text, send_photo_album, build_caption,
    send_preview, wait_for_decision, edit_preview,
)
from scheduler import (
    load_state, save_state, update_state_after_run, now_wib,
)
from stats import generate_stats
from photo_dedup import move_to_used, is_photo_known

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".heic"}
DROP_DIR      = os.path.join(BASE_DIR, "drop")
LOG_FILE      = os.path.join(BASE_DIR, "run_log.txt")
DECISIONS_LOG = os.path.join(BASE_DIR, "decisions.jsonl")
DOWNLOADS_DIR = os.path.expanduser("~/Downloads")
STATS_INTERVAL_DAYS = 7


def write_log(entries: list):
    timestamp = now_wib().strftime("%Y-%m-%d %H:%M WIB")
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        for entry in entries:
            f.write(f"{timestamp} — {entry}\n")


def log_decision(account: str, decision: str, attempt: int, content: dict, slot: str = ""):
    record = {
        "datetime": now_wib().strftime("%Y-%m-%d %H:%M WIB"),
        "slot":     slot,
        "account":  account,
        "decision": decision,
        "attempt":  attempt,
        "format":   content.get("format", ""),
        "title":    content.get("title", ""),
        "slides":   content.get("slides", []),
        "audio":    content.get("audio_mood", ""),
    }
    with open(DECISIONS_LOG, "a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")


def collect_downloads():
    if not os.path.exists(DOWNLOADS_DIR):
        return
    li_files = [
        os.path.join(DOWNLOADS_DIR, f)
        for f in os.listdir(DOWNLOADS_DIR)
        if f.startswith("LI_") and os.path.splitext(f)[1].lower() in IMAGE_EXTENSIONS
    ]
    if not li_files:
        return
    os.makedirs(DROP_DIR, exist_ok=True)
    new_files = [p for p in li_files if not is_photo_known(os.path.basename(p))]
    skipped   = len(li_files) - len(new_files)
    if skipped:
        print(f"\n[0a] {skipped} duplicate(s) skipped.")
    if not new_files:
        return
    print(f"\n[0a] {len(new_files)} photo(s) found in Downloads → moving to drop/...")
    for path in new_files:
        shutil.move(path, os.path.join(DROP_DIR, os.path.basename(path)))


def distribute_photos():
    if not os.path.exists(DROP_DIR):
        return
    photos = [
        os.path.join(DROP_DIR, f)
        for f in os.listdir(DROP_DIR)
        if os.path.splitext(f)[1].lower() in IMAGE_EXTENSIONS
    ]
    n_accounts  = len(ACCOUNTS)
    per_account = len(photos) // n_accounts
    if per_account == 0:
        return

    random.shuffle(photos)
    print(f"\n[0] Distributing {len(photos)} photos → {per_account} per account...")

    for i, account in enumerate(ACCOUNTS):
        dest  = os.path.join(INBOX_DIR, account["id"])
        os.makedirs(dest, exist_ok=True)
        chunk = photos[i * per_account : (i + 1) * per_account]
        for photo_path in chunk:
            shutil.move(photo_path, os.path.join(dest, os.path.basename(photo_path)))
        print(f"  ✅ @{account['username']} ← {len(chunk)} photos")

    leftover = len(photos) % n_accounts
    if leftover:
        print(f"  ⚠️  {leftover} leftover photo(s) stay in drop/")


def setup_folders():
    for account in ACCOUNTS:
        os.makedirs(os.path.join(INBOX_DIR, account["id"]), exist_ok=True)
    os.makedirs(OVERLAY_DIR, exist_ok=True)


def inbox_photos(account_id: str) -> List[str]:
    folder = os.path.join(INBOX_DIR, account_id)
    if not os.path.exists(folder):
        return []
    files = [
        os.path.join(folder, f)
        for f in os.listdir(folder)
        if f.startswith("LI_") and os.path.splitext(f)[1].lower() in IMAGE_EXTENSIONS
    ]
    random.shuffle(files)
    return files[:PHOTOS_PER_ACCOUNT]


def clear_overlays():
    if os.path.exists(OVERLAY_DIR):
        shutil.rmtree(OVERLAY_DIR)
    os.makedirs(OVERLAY_DIR, exist_ok=True)


def maybe_send_weekly_stats():
    state    = load_state()
    last_str = state.get("last_stats_sent")
    if last_str:
        last      = datetime.fromisoformat(last_str)
        days_gone = (now_wib().replace(tzinfo=None) - last.replace(tzinfo=None)).days
        if days_gone < STATS_INTERVAL_DAYS:
            return

    print("\n[Stats] Sending weekly stats...")
    try:
        send_text(f"📊 Weekly Stats\n\n{generate_stats()}")
        state["last_stats_sent"] = now_wib().isoformat()
        save_state(state)
    except Exception as e:
        print(f"  Stats failed: {e}")


def run_once() -> bool:
    print("\n" + "=" * 60)
    print(f"  RUN STARTED — {now_wib().strftime('%Y-%m-%d %H:%M WIB')}")
    print("=" * 60)

    slot = now_wib().strftime("%H:%M")

    setup_folders()
    clear_overlays()
    collect_downloads()
    distribute_photos()

    print("\n[1] Checking inbox photos...")
    account_photos: Dict[str, List[str]] = {}
    ready, skipped = [], []

    for account in ACCOUNTS:
        acc_id = account["id"]
        photos = inbox_photos(acc_id)
        account_photos[acc_id] = photos
        count  = len(photos)
        if count >= PHOTOS_PER_ACCOUNT:
            ready.append(account)
            print(f"  ✅ @{account['username']}: {count}/{PHOTOS_PER_ACCOUNT} photos")
        else:
            skipped.append(account)
            print(f"  ❌ @{account['username']}: {count}/{PHOTOS_PER_ACCOUNT} photos")

    for account in skipped:
        count = len(account_photos[account["id"]])
        send_text(f"⚠️ @{account['username']}: not enough photos ({count}/{PHOTOS_PER_ACCOUNT}) — skipped.")

    if not ready:
        print("\nABORTED: No accounts have enough photos.")
        return False

    print(f"\n[2] Approval flow — {len(ready)} account(s)...")
    send_text(f"🔔 {len(ready)} account(s) ready. Tap to approve each one.")

    rotation     = load_rotation()
    content_list = []
    log_entries  = []
    reset_run_state()
    run_slides: List[str] = []

    for account in ready:
        acc_id   = account["id"]
        username = account["username"]
        photos   = inbox_photos(acc_id)

        if len(photos) < PHOTOS_PER_ACCOUNT:
            continue

        attempt = 0

        while True:
            attempt += 1
            print(f"\n  @{username} — generating (attempt {attempt})...")

            fmt = pick_format(acc_id, rotation)
            if acc_id not in rotation:
                rotation[acc_id] = []
            rotation[acc_id].append(fmt)
            if len(rotation[acc_id]) > 10:
                rotation[acc_id] = rotation[acc_id][-10:]

            content = generate_for_account(acc_id, username, fmt, prior_slides=run_slides)
            run_slides.extend(content.get("slides", []))
            content["account_id"] = acc_id
            content["username"]   = username

            msg_id, offset = send_preview(content, attempt)
            decision = wait_for_decision(msg_id, offset)

            if decision == "send":
                log_decision(username, "send", attempt, content, slot=slot)
                edit_preview(msg_id, f"✅ @{username} — sending...")
                print(f"  ✅ Approved — burning + sending @{username}...")
                rendered = render_slides(acc_id, photos, content["slides"])
                try:
                    send_photo_album(rendered, build_caption(content))
                    move_to_used(acc_id, photos)
                    content_list.append(content)
                    log_entries.append(f"✅ @{username} [{fmt}] — {content.get('title', '')}")
                except Exception as e:
                    print(f"  ❌ Upload failed for @{username}: {e}")
                    send_text(f"❌ @{username} — upload failed. Retry: python3 main.py --once")
                    log_entries.append(f"❌ @{username} upload failed: {e}")
                break

            elif decision == "skip":
                log_decision(username, "skip", attempt, content, slot=slot)
                edit_preview(msg_id, f"⏭ @{username} — skipped.")
                log_entries.append(f"⏭ @{username} skipped")
                if rotation.get(acc_id):
                    rotation[acc_id].pop()
                break

            else:
                log_decision(username, "redo", attempt, content, slot=slot)
                edit_preview(msg_id, f"🔄 @{username} — regenerating...")

    if content_list:
        state = load_state()
        state = update_state_after_run(state, content_list, rotation)
        save_state(state)

    maybe_send_weekly_stats()

    for account in skipped:
        count = len(account_photos[account["id"]])
        log_entries.append(f"❌ @{account['username']} skipped ({count}/{PHOTOS_PER_ACCOUNT} photos)")
    write_log(log_entries)

    print("\n" + "=" * 60)
    print("  DONE ✅ Check Telegram — download photos, post to TikTok.")
    print("=" * 60)
    return True


def main():
    print("=" * 60)
    print("  LOCKED IN — Content Automation")
    print("=" * 60)
    run_once()


if __name__ == "__main__":
    main()
