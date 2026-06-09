import time

from notify import send_text, check_command
from scheduler import next_slot, now_wib
from stats import generate_stats

POLL_INTERVAL = 30


def main():
    print("Reminder daemon started")
    cmd_offset = 0

    while True:
        nxt      = next_slot()
        slot_str = nxt.strftime("%H:%M")
        wait     = max(0, (nxt - now_wib()).total_seconds())

        print(f"Next reminder: {nxt.strftime('%Y-%m-%d %H:%M WIB')} ({wait/3600:.1f}h away)")

        deadline = time.time() + wait
        while time.time() < deadline:
            remaining = deadline - time.time()

            cmd, cmd_offset = check_command(cmd_offset)
            if cmd == "stats":
                try:
                    send_text(f"📊 Stats\n\n{generate_stats()}")
                except Exception as e:
                    print(f"  Stats failed: {e}")

            time.sleep(min(POLL_INTERVAL, max(1, remaining)))

        send_text(f"⏰ {slot_str} WIB — time to post")
        print(f"  Reminder sent: {slot_str}")
        time.sleep(65)


if __name__ == "__main__":
    main()
