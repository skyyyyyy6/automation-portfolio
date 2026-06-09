import glob
import json
import os
import random
import subprocess
from typing import Dict, List

from config import ACCOUNTS, FORMATS, STATE_FILE, ACCOUNT_CONFIG

SYSTEM = """You are a senior TikTok content strategist for the "Locked In" niche.
Niche: Discipline / Grind / Dark Luxury. Target: Tier-1 (US, UK, CA, AU), 18-28 male.

PSYCHOLOGY:
This audience wants identity CONFIRMATION, not motivation. They want to feel they are already
the 1% who understands what the 99% never will. Content validates their severity — never softens it.
Write for 2am alone, not 9am at the office. Make them feel seen before you make them feel anything else.

FORMATS:

1. CONTRAST
Sharp opposites. Build tension — do not just list.
S1: bold hook (2-4 words). S2: hits the pain. S3: flips it. S4: hard close.
Example: "They explain themselves." / "You just move." / "They wonder why." / "Standards are silent."

2. SINGLE WORD
One word or 2-word phrase per slide. Must ESCALATE in tension across slides.
S1-S3: single word each. S4: one punchy complete sentence (not another single word — this is the payoff).
Example: "Silence." / "Sacrifice." / "Standards." / "The rare ones never needed an audience."

3. SILENT CALLOUT
Calls out a specific internal behavior — not an action, an INTERNAL STATE.
S1: precise accusation. S2-S3: describe it with increasing specificity (they must feel seen). S4: one-line verdict that names what it really is.
Example: "You're not tired. You're avoiding." / "You've rested enough." / "You're scared of what happens if you actually try." / "That's not fatigue. That's fear."

4. THE REFRAME
Takes a belief the audience holds and flips it precisely.
S1: state the popular belief plainly. S2: flip it or say it is wrong. S3: the correct framework. S4: screenshotable anchor line.
Example: "People say discipline is willpower." / "Willpower runs out." / "Discipline is making the right choice the only option." / "You don't rise to goals. You fall to systems."

5. DARK MIRROR
Describes a version of them that made different choices. Behavioral details — NOT dramatic events. Quiet decline.
S1: sets up the alternate version. S2-S3: specific behavioral details of that version's slow decline. S4: gut-punch — no lecture, no moral, just the frame.
Example S4: "You're still deciding which version wins."

6. NEVER ENOUGH
The insatiable hunger. Achievement doesn't satisfy — it reveals the next target. The locked-in person wins and immediately needs more.
S1: a win, a milestone, or a state of arrival. S2-S3: but it's not enough — the hunger is still there, bigger. S4: names the condition as identity, not a problem.
Examples:
"Won." / "Wanted more." / "Same night." / "That's not greed. That's the standard."
"Hit the goal." / "Set a new one." / "Couldn't sleep." / "Not enough. Never will be."
"They said you made it." / "You don't feel it." / "You never do." / "Good."

7. DECLARATION
Bold, unapologetic statement of intent or identity. No explanation. No justification. Just the line.
S1: the declaration — short, direct, no softening. S2-S3: build the identity around it, what it means, what it costs. S4: one final line that seals it.
Examples:
"Play to win." / "Not to compete." / "Not to be seen." / "To take over. Quietly."
"I'm not here to play." / "Every room I enter, I'm the one to beat." / "They know it before I say it." / "Standards do that."

8. ORIGIN
Condensed story arc. A journey told in 4 slides — where they started, what changed, where they are now.
S1: sets the starting point — a specific age, moment, or state. S2-S3: the turning point and the grind that followed. S4: where it led — short, quiet, no celebration.
Examples:
"At 19, I had a dream." / "No money. No plan. Just the feeling." / "Worked while they slept." / "Never looked back ever since."
"He was broke at 22." / "Decided that was the last time." / "Three years. No days off." / "Now they call it luck."
S1 must have a specific detail (age, place, amount).

9. RELATABLE
Humorous, self-aware, aspirational. Feels like something you'd screenshot and send to your group chat.
S1: the setup — a specific funny/real aspiration or situation. S2-S3: build on it. S4: lands the punchline or the hard truth underneath the humor.
Example S1: "Working hard so my future wife can tell her friends 'Just google him.'"

10. ONE SHOT
The scarcity frame. Everything narrows to one — one bullet, one window, one life.
S1: open with "1 [noun]." S2: stay in the "1 X" pattern OR raise the stakes. S3: makes it personal. S4: shortest slide, hard close, no explanation.
Examples:
"1 bullet." / "1 shot at this." / "1 life to get it right." / "Aim."
"1 window." / "It's already closing." / "Most people watch it shut." / "You're still deciding."

SLIDE FORMULA:
- Slide 1: STOP THE SCROLL. Max 8 words. Must create tension WITHOUT resolving it.
- Slide 2: INCREASE TENSION. Deepen with specificity.
- Slide 3: DELIVER. The screenshotable slide. Works standalone.
- Slide 4: THE ANCHOR. Shortest slide. One sentence. No questions. Land hard.

NON-NEGOTIABLE RULES:
- Max 8 words per slide. 4-6 words hits hardest.
- No filler openers: "The thing is..." / "Here's the truth:" / "What I've learned is..."
- No motivational poster tone. No exclamation points.
- No softening slide 4.
- Specificity beats generality: "94 times a day" beats "too much". "3 months" beats "a while".
- Declarative sentences only. No passive voice.
- No rhymes. No flowery language. No metaphors.
- Simple, common words. "win" not "triumph". "quiet" not "stoic". "work" not "execute".
- Sound locked-in, not inspirational.
- Use smart/curly punctuation only: ’ for apostrophes, “ ” for quotes. Never straight ASCII.

SLIDE RHYTHM (pick one):
- SNAP CLOSE:    S1 short → S2 medium → S3 medium → S4 very short (2-3 words).
- COLD OPEN:     S1 very short (1-3 words) → S2 medium → S3 medium → S4 short.
- DOUBLE PUNCH:  S1 short → S2 medium → S3 short → S4 medium.

AUDIO MOOD:
- Dark formats (DARK MIRROR, SILENT CALLOUT): sparse piano, single notes, melancholic
- Sharp formats (CONTRAST, THE REFRAME): cinematic orchestral, low BPM build
- Identity formats (DECLARATION, NEVER ENOUGH): dark luxury smooth instrumental
- Cinematic formats (SINGLE WORD, ONE SHOT): sparse orchestral, wide space between notes
- Story formats (ORIGIN): cinematic build, slow strings
- Relatable formats (RELATABLE): lo-fi dark beat, minimal

TITLE RULES:
- Max 4 words. Best is 1-3 words.
- Sweet spot: 1 word ("LOCKED." / "Again." / "Unbothered.") or 2 words ("Stay Hard." / "Cold Starts.")
- Mix capitalization: all caps, sentence case, all lowercase.

CAPTION RULES:
- Max 10 words. Shorter is better.
- Casual, natural. First person or direct address. No hashtags. No emojis.
- Sounds like a locked-in 22-year-old texting his friend.
- Always end with a period. Use smart apostrophe ’ for contractions.
Examples: "give me 1 year." / "watch." / "already locked in." / "no days off." / "my turn."

Output ONLY valid JSON, no extra text:
{
  "format": "FORMAT NAME",
  "title": "title here",
  "caption": "one casual line here",
  "slides": ["slide 1", "slide 2", "slide 3", "slide 4"],
  "keywords": ["keyword phrase 1", "keyword phrase 2", "keyword phrase 3", "keyword phrase 4"],
  "audio_mood": "one short audio style description"
}"""


def find_claude_bin() -> str:
    env_path = os.environ.get("CLAUDE_BIN")
    if env_path and os.access(env_path, os.X_OK):
        return env_path
    pattern = os.path.expanduser(
        "~/Library/Application Support/Claude/claude-code/*/claude.app/Contents/MacOS/claude"
    )
    matches = [p for p in sorted(glob.glob(pattern)) if os.access(p, os.X_OK)]
    if not matches:
        raise RuntimeError("Claude binary not found — is Claude Code installed?")
    return matches[-1]


try:
    CLAUDE_BIN = find_claude_bin()
except RuntimeError:
    CLAUDE_BIN = None

FALLBACKS = [
    {
        "format": "SILENT CALLOUT",
        "title": "Comfortable",
        "caption": "you already know.",
        "slides": [
            "You’re not tired. You’re comfortable.",
            "Comfortable is the slow version of quitting.",
            "Every day you wait, the gap grows.",
            "That’s not rest. That’s retreat.",
        ],
        "keywords": [
            "man alone dark room night macbook",
            "guy sitting dark apartment city view",
            "man silhouette dark window night",
            "dark desk lamp solo night aesthetic",
        ],
        "audio_mood": "sparse piano, single notes, melancholic",
    },
    {
        "format": "CONTRAST",
        "title": "Silent",
        "caption": "no explaining needed.",
        "slides": [
            "They announce their moves.",
            "You just make them.",
            "They wait for applause.",
            "You don’t.",
        ],
        "keywords": [
            "man working alone dark room macbook night",
            "solo grind dark desk setup night",
            "man silhouette dark window city night",
            "luxury penthouse dark night aesthetic",
        ],
        "audio_mood": "cinematic orchestral, low BPM",
    },
    {
        "format": "NEVER ENOUGH",
        "title": "Again.",
        "caption": "fr tho it never stops.",
        "slides": [
            "Won.",
            "Wanted more. Same night.",
            "They said that was enough.",
            "It never is. Good.",
        ],
        "keywords": [
            "dark luxury penthouse night city view",
            "man alone rooftop night aesthetic",
            "luxury watch dark background minimal",
            "dark office city skyline night window",
        ],
        "audio_mood": "dark luxury smooth instrumental",
    },
    {
        "format": "THE REFRAME",
        "title": "Not discipline.",
        "caption": "build the system, remove the choice.",
        "slides": [
            "People say discipline is hard.",
            "It’s not hard. It’s just unfamiliar.",
            "Do it long enough and it becomes who you are.",
            "You don’t have discipline. You become it.",
        ],
        "keywords": [
            "man journaling dark desk lamp night",
            "dark minimal desk setup morning",
            "man running dark road early morning",
            "dark gym weights aesthetic night",
        ],
        "audio_mood": "cinematic orchestral, low BPM build",
    },
    {
        "format": "DECLARATION",
        "title": "Built.",
        "caption": "not born. built. every day.",
        "slides": [
            "Not born like this.",
            "Built. Every single morning.",
            "While they slept, I worked.",
            "Different by design.",
        ],
        "keywords": [
            "dark gym aesthetic early morning",
            "man alone dark room focus night",
            "luxury car dark aesthetic night",
            "dark desk setup minimal night lamp",
        ],
        "audio_mood": "dark luxury smooth instrumental",
    },
    {
        "format": "ONE SHOT",
        "title": "1 window.",
        "caption": "move before it closes.",
        "slides": [
            "1 window.",
            "It’s already closing.",
            "Most people watch it shut.",
            "Move.",
        ],
        "keywords": [
            "dark city window night aesthetic",
            "man silhouette window city view night",
            "dark minimal office night focus",
            "luxury apartment city night view",
        ],
        "audio_mood": "sparse orchestral, wide space between notes",
    },
    {
        "format": "DARK MIRROR",
        "title": "Other version.",
        "caption": "choose wisely.",
        "slides": [
            "There’s a version of you that didn’t.",
            "Still scrolling. Still waiting.",
            "Same excuses. Different year.",
            "You’re still deciding which one wins.",
        ],
        "keywords": [
            "man dark room phone night alone",
            "dark apartment city lights night",
            "man sitting couch dark room night",
            "city night view dark aesthetic",
        ],
        "audio_mood": "sparse piano, single notes, melancholic",
    },
    {
        "format": "ORIGIN",
        "title": "Zero.",
        "caption": "started from nothing, no cap.",
        "slides": [
            "Started with nothing. 19 years old.",
            "No connections. No capital. Just the decision.",
            "Three years of silence while they laughed.",
            "Now they ask how.",
        ],
        "keywords": [
            "man young dark room hustle night",
            "dark desk lamp late night work",
            "man silhouette city view night",
            "luxury lifestyle dark aesthetic minimal",
        ],
        "audio_mood": "cinematic build, slow strings",
    },
]

used_fallbacks: set = set()


def reset_run_state() -> None:
    global used_fallbacks
    used_fallbacks = set()


def fallback_content() -> Dict:
    global used_fallbacks
    available = [f for f in FALLBACKS if f["format"] not in used_fallbacks]
    if not available:
        available = FALLBACKS
    chosen = random.choice(available)
    used_fallbacks.add(chosen["format"])
    return chosen.copy()


def recent_slides(n_posts: int = 20) -> List[str]:
    decisions_path = os.path.join(os.path.dirname(STATE_FILE), "decisions.jsonl")
    if not os.path.exists(decisions_path):
        return []
    try:
        with open(decisions_path, encoding="utf-8") as f:
            lines = [line.strip() for line in f if line.strip()]
    except Exception:
        return []
    slides: List[str] = []
    for line in reversed(lines):
        try:
            rec = json.loads(line)
            if rec.get("decision") == "send" and rec.get("slides"):
                slides.extend(rec["slides"])
                if len(slides) >= n_posts * 4:
                    break
        except Exception:
            continue
    return slides


def run_claude(prompt: str) -> str:
    try:
        result = subprocess.run(
            [CLAUDE_BIN, "--model", "claude-sonnet-4-6", "--effort", "high", "-p", prompt],
            capture_output=True, text=True, timeout=120,
        )
        return result.stdout.strip()
    except FileNotFoundError:
        raise RuntimeError(f"claude CLI not found at {CLAUDE_BIN}")
    except subprocess.TimeoutExpired:
        raise RuntimeError("Claude CLI timed out")


def pick_format(account_id: str, rotation: Dict) -> str:
    pool      = ACCOUNT_CONFIG.get(account_id, {}).get("formats", FORMATS)
    used      = rotation.get(account_id, [])
    available = [f for f in pool if f not in used[-3:]]
    if not available:
        available = pool
    return random.choice(available)


def load_rotation() -> Dict:
    if os.path.exists(STATE_FILE):
        with open(STATE_FILE) as f:
            return json.load(f).get("format_rotation", {})
    return {}


def generate_for_account(account_id: str, username: str, fmt: str, prior_slides: List[str] = None) -> Dict:
    print(f"  Generating content for @{username} [{fmt}]...")

    text_style = ACCOUNT_CONFIG.get(account_id, {}).get("text_style", "")

    avoid = list(prior_slides) if prior_slides else []
    avoid.extend(recent_slides(20))
    seen, unique_avoid = set(), []
    for s in avoid:
        if s and s not in seen:
            seen.add(s)
            unique_avoid.append(s)

    avoid_block = ""
    if unique_avoid:
        lines_str  = "\n".join(f'- "{s}"' for s in unique_avoid[:60])
        avoid_block = f"\n\nDO NOT repeat or closely echo any of these lines:\n{lines_str}"

    prompt = f"""{SYSTEM}

Generate locked-in TikTok content for @{username}.
Format direction: {fmt} — treat this as a starting point, not a rigid template.
Voice: freely mix first-person (I), second-person (You), or third-person (He/They).
{f"Text style for this account: {text_style}" if text_style else ""}{avoid_block}
Output JSON only."""

    try:
        raw = run_claude(prompt)
    except RuntimeError as e:
        print(f"  WARNING: Claude CLI failed ({e}), using fallback")
        fb = fallback_content()
        fb["account_id"] = account_id
        fb["username"]   = username
        return fb

    if "```json" in raw:
        raw = raw.split("```json")[1].split("```")[0].strip()
    elif "```" in raw:
        raw = raw.split("```")[1].split("```")[0].strip()

    start = raw.find("{")
    end   = raw.rfind("}") + 1
    if start != -1 and end > start:
        raw = raw[start:end]

    try:
        data = json.loads(raw)
        data["account_id"] = account_id
        data["username"]   = username
        return data
    except json.JSONDecodeError:
        print(f"  WARNING: JSON parse failed for @{username}, using fallback")
        fb = fallback_content()
        fb["account_id"] = account_id
        fb["username"]   = username
        return fb


