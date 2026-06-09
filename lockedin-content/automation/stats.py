import json
import os
from collections import defaultdict
from datetime import datetime, timedelta

from config import BASE_DIR

DECISIONS_LOG = os.path.join(BASE_DIR, "decisions.jsonl")
GROWTH_FILE   = os.path.join(BASE_DIR, "growth.txt")


def load_decisions():
    if not os.path.exists(DECISIONS_LOG):
        return []
    records = []
    with open(DECISIONS_LOG, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                try:
                    records.append(json.loads(line))
                except json.JSONDecodeError:
                    pass
    return records


def load_growth() -> dict:
    if not os.path.exists(GROWTH_FILE):
        return {}
    latest = {}
    with open(GROWTH_FILE, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            parts = line.split()
            if len(parts) < 4:
                continue
            try:
                latest[parts[1]] = (parts[0], int(parts[2]), int(parts[3]))
            except (ValueError, IndexError):
                pass
    return latest


def parse_dt(s: str):
    try:
        return datetime.strptime(s[:16], "%Y-%m-%d %H:%M")
    except Exception:
        return None


def generate_stats(records=None) -> str:
    if records is None:
        records = load_decisions()

    if not records:
        return "No data yet — run the automation first."

    div  = "=" * 44
    thin = "-" * 44

    sent_records = [r for r in records if r["decision"] == "send"]
    total_sent   = len(sent_records)
    total_redo   = len([r for r in records if r["decision"] == "redo"])
    total_skip   = len([r for r in records if r["decision"] == "skip"])

    now      = datetime.now()
    week_ago = now - timedelta(days=7)
    recent   = [r for r in sent_records if (parse_dt(r["datetime"]) or datetime.min) >= week_ago]

    days_map = defaultdict(int)
    for r in recent:
        dt = parse_dt(r["datetime"])
        if dt:
            days_map[dt.strftime("%a %b %d")] += 1

    slot_sent  = defaultdict(int)
    slot_total = defaultdict(int)

    for r in records:
        slot = r.get("slot", "").strip()
        if not slot or r["decision"] == "redo":
            continue
        slot_total[slot] += 1
        if r["decision"] == "send":
            slot_sent[slot] += 1

    fmt_total = defaultdict(int)
    fmt_sent  = defaultdict(int)
    fmt_redo  = defaultdict(int)
    fmt_attempts   = defaultdict(list)

    for r in records:
        fmt = r.get("format", "UNKNOWN")
        fmt_total[fmt] += 1
        if r["decision"] == "send":
            fmt_sent[fmt] += 1
            fmt_attempts[fmt].append(r.get("attempt", 1))
        elif r["decision"] == "redo":
            fmt_redo[fmt] += 1

    all_fmts = sorted(
        fmt_total.keys(),
        key=lambda fmt: fmt_sent[fmt] / fmt_total[fmt] if fmt_total[fmt] else 0,
        reverse=True,
    )

    acc_sent = defaultdict(int)
    acc_skip = defaultdict(int)
    acc_redo = defaultdict(int)

    for r in records:
        acc = r.get("account", "?")
        if r["decision"] == "send":
            acc_sent[acc] += 1
        elif r["decision"] == "skip":
            acc_skip[acc] += 1
        elif r["decision"] == "redo":
            acc_redo[acc] += 1

    all_accs  = sorted(set(list(acc_sent) + list(acc_skip) + list(acc_redo)))
    all_slots = sorted(slot_total.keys())
    growth    = load_growth()

    lines = []

    lines.append(div)
    lines.append("  LOCKED IN — Stats")
    lines.append(f"  {total_sent} sent  {total_redo} redone  {total_skip} skipped")
    lines.append(f"  Last 7 days: {len(recent)} posts")
    lines.append(div)

    if growth:
        lines.append("\nGROWTH (latest)")
        for acc, (date, followers, views) in sorted(growth.items()):
            lines.append(f"  @{acc:<20}  {followers:,} followers  {views:,} views  [{date}]")
        lines.append(thin)

    if all_slots:
        lines.append("\nSLOT PERFORMANCE")
        for slot in all_slots:
            total = slot_total[slot]
            sent  = slot_sent[slot]
            rate  = sent / total if total else 0
            bar   = "█" * round(rate * 8) + "░" * (8 - round(rate * 8))
            lines.append(f"  {slot}   {bar}  {rate*100:.0f}%  ({sent}/{total} sent)")
        lines.append(thin)

    lines.append("\nFORMAT WIN RATES")
    for fmt in all_fmts:
        total = fmt_total[fmt]
        sent = fmt_sent[fmt]
        rate = sent / total if total else 0
        bar  = "█" * round(rate * 8) + "░" * (8 - round(rate * 8))
        attempts = fmt_attempts[fmt]
        avg      = f"{sum(attempts)/len(attempts):.1f}x" if attempts else "-"
        lines.append(f"  {fmt:<22} {bar}  {rate*100:.0f}%  avg {avg}")
    lines.append(thin)

    lines.append("\nBY ACCOUNT")
    for acc in all_accs:
        lines.append(f"  @{acc:<22} {acc_sent[acc]} sent  {acc_skip[acc]} skip  {acc_redo[acc]} redo")
    lines.append(thin)

    lines.append("\nLAST 7 DAYS")
    if days_map:
        for day in sorted(days_map):
            bar = "█" * days_map[day]
            lines.append(f"  {day}  {bar} {days_map[day]}")
    else:
        lines.append("  No posts in last 7 days")
    lines.append(thin)

    lines.append("\nINSIGHTS")
    if all_fmts:
        best  = all_fmts[0]
        worst = all_fmts[-1]
        lines.append(f"  ✅ Best format:  {best} ({fmt_sent[best]}/{fmt_total[best]})")
        if fmt_redo[worst] >= 2:
            lines.append(f"  ⚠️  Redo-heavy:  {worst} — consider dropping")
    if all_slots:
        worst_slot = min(all_slots, key=lambda s: slot_sent[s] / slot_total[s] if slot_total[s] else 1)
        worst_rate = slot_sent[worst_slot] / slot_total[worst_slot] if slot_total[worst_slot] else 0
        if worst_rate < 0.5 and slot_total[worst_slot] >= 5:
            lines.append(f"  ⚠️  Dead slot:    {worst_slot} — only {worst_rate*100:.0f}% sent, consider cutting")

    lines.append(div)
    return "\n".join(lines)


if __name__ == "__main__":
    print(generate_stats())
