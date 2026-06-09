# Locked In — TikTok Content Automation

An end-to-end automation pipeline that generates, overlays, and delivers TikTok slideshow content to Telegram on a daily schedule — ready to post.

> **Content language note:** All generated copy is in Bahasa Indonesia, targeting the Indonesian TikTok market. Niche: discipline / grind / dark luxury, 18–28 male.

---

## System Overview

| # | Component | What It Does | File |
|---|-----------|-------------|------|
| 01 | Tampermonkey Script | One-click Pinterest photo upload to VPS inbox | `tampermonkey.js` |
| 02 | Inbox Server | Receives photos via HTTP, distributes across accounts, `/status` bot | `inbox_server.py` |
| 03 | Content Generator | Picks a viral format, generates 4-slide Indonesian copy via Claude CLI | `generate.py` |
| 04 | Photo Overlay + Sender | Burns slide text onto photos, sends album to Telegram | `run_account.py` |
| 05 | n8n Workflow | VPS scheduler — cron trigger → If (photos ready) → run both accounts | n8n |
| 06 | Interactive Orchestrator | Full pipeline with Telegram approval flow (local / dev use) | `main.py` |
| 07 | Approval Flow | Sends preview to Telegram — Send / Redo / Skip per account | `notify.py` |
| 08 | Scheduler | Tracks post slots (WIB), state, format rotation | `scheduler.py` |
| 09 | Reminder Daemon | Sends Telegram ping at each scheduled slot | `remind.py` |

---

## How It Works

```
Pinterest tab (browser)
     ↓  Tampermonkey — one click
inbox_server.py (VPS)  ←  base64 POST  ←  browser memory (never saved to disk)
     ↓  stores to automation/inbox/account1|account2/

[Scheduled slot — n8n on VPS]
Schedule Trigger → Execute a command → If (photos ready)
  ├─ generate.py account1    Claude CLI → 4-slide Indonesian JSON → /tmp/content_account1.json
  │    └─ run_account.py account1    burn text on 4 photos → send album to Telegram
  └─ generate.py account2    Claude CLI → 4-slide Indonesian JSON → /tmp/content_account2.json
       └─ run_account.py account2    burn text on 4 photos → send album to Telegram
     ↓
Telegram  →  download  →  post to TikTok
```

---

## Folder Structure

```
automation/
├── main.py            interactive orchestrator (local/dev — Telegram approval flow)
├── config.py          accounts, slots, paths, format list
├── content.py         Claude CLI integration for interactive flow
├── overlay.py         Pillow text burn (used by interactive flow)
├── notify.py          Telegram Bot API — preview, album, polling
├── scheduler.py       slot timing, state persistence
├── photo_dedup.py     used-photo tracking
├── stats.py           weekly format + slot performance report
├── remind.py          standalone reminder daemon
├── inbox_server.py    VPS HTTP server — photo intake
├── generate.py        VPS content generator — Claude CLI → 4-slide Indonesian JSON
├── run_account.py     VPS runner — burn text on photos → send album to Telegram
├── requirements.txt
├── inbox/             received photos, per account
├── overlays/          rendered slides (cleared each run)
└── drop/              staging area before distribution
```

---

## Setup

```bash
cd automation
pip install -r requirements.txt
```

Create a `.env` file inside `automation/`:

```
BOT_TOKEN=your_telegram_bot_token
CHAT_ID=your_telegram_chat_id
```

For the VPS (`inbox_server.py`), set the same vars as systemd `Environment=` directives. Override paths if needed:

```
INBOX_DIR=/your/custom/inbox/path
OVERLAY_DIR=/your/custom/overlays/path
```

Run the interactive orchestrator:

```bash
python3 main.py
```

Run the reminder daemon separately (optional):

```bash
python3 remind.py
```

---

## Screenshots

**n8n Workflow — VPS Scheduling**

![n8n workflow](output/screenshot1.jpeg)

*Schedule Trigger orchestrates content generation and delivery for both accounts*

**Telegram Delivery Output**

![Telegram delivery](output/screenshot2.jpeg)

*4-slide photo album delivered with caption, hashtags, and audio suggestion*

---

## Skills Demonstrated

- End-to-end automation pipeline (browser → VPS → AI → messaging → delivery)
- Browser extension development (Tampermonkey, GM API, arraybuffer → base64)
- HTTP server without a framework (Python stdlib `http.server`)
- Image processing with supersampling for crisp mobile text rendering (Pillow)
- AI content generation via CLI subprocess with fallback handling (Claude)
- Telegram Bot API — document albums, inline keyboards, long-polling approval flow
- n8n workflow orchestration with conditional branching on VPS
- State management and format rotation across runs
- systemd service management for persistent VPS processes

---

## About

Built to automate a personal TikTok content workflow. Automated everything. Each component solved a real problem — from Pinterest's anti-download headers to PIL's blurry text on mobile screens to keeping content non-repetitive across runs.

Still running. Still iterating.
