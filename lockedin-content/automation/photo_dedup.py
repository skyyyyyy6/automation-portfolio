import os
import shutil

from config import BASE_DIR, INBOX_DIR, ACCOUNTS

DROP_DIR = os.path.join(BASE_DIR, "drop")


def used_dir(account_id: str) -> str:
    return os.path.join(INBOX_DIR, account_id, "used")


def move_to_used(account_id: str, photo_paths: list):
    dest = used_dir(account_id)
    os.makedirs(dest, exist_ok=True)
    for path in photo_paths:
        if os.path.exists(path):
            shutil.move(path, os.path.join(dest, os.path.basename(path)))


def is_photo_known(filename: str) -> bool:
    if os.path.exists(os.path.join(DROP_DIR, filename)):
        return True
    for account in ACCOUNTS:
        acc_inbox = os.path.join(INBOX_DIR, account["id"])
        if os.path.exists(os.path.join(acc_inbox, filename)):
            return True
        if os.path.exists(os.path.join(used_dir(account["id"]), filename)):
            return True
    return False


