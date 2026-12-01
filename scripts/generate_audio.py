#!/usr/bin/env python3
"""
FREE Bangla text-to-speech generator (Microsoft Edge neural voices via edge-tts).

No API key, no credit card, no signup. Uses the same free voices as Edge's
"Read aloud". Default voice is bn-BD-NabanitaNeural (Bangladeshi / Dhaka accent).

Produces exactly the same output as the Google generator, so the on-page player
and sentence highlighting work unchanged:
  public/audio/manifest.json
  public/audio/<hash>.mp3        (all sentence clips concatenated)
  public/audio/<hash>.json       ({ computedDuration, segments:[{t,d,text}] })

Setup (one time):
  python3 -m venv .venv
  .venv/bin/pip install edge-tts
Run:
  npm run audio                 # -> ./scripts/audio.sh -> this file
  npm run audio -- --dry        # preview segments, NO network, no edge-tts needed
  npm run audio -- --dry --show

Config via env:
  TTS_VOICE (default bn-BD-NabanitaNeural; others: bn-BD-PradeepNeural,
            bn-IN-TanishaaNeural, bn-IN-BashkarNeural)
  TTS_RATE (e.g. "+0%", "-10%"), TTS_SEGMENT (sentence|paragraph),
  TTS_MAX_CHARS (default 100000), TTS_CONCURRENCY (default 4)
"""
import os
import re
import sys
import json
import time
import base64
import hashlib
import asyncio
from collections import Counter
import shutil
import subprocess
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BLOG_DIR = ROOT / "src/content/blog"
JOURNEY_DIR = ROOT / "src/content/journey"
OUT_DIR = ROOT / "public/audio"
MANIFEST_PATH = OUT_DIR / "manifest.json"
TRACKER_PATH = ROOT / ".claude/audio-migration-tracker.md"

# TTS_ENGINE=gemini → Google Gemini TTS (free tier: 10 requests/day/model, one
# request ≈ GEMINI_CHARS of text). Default "edge" keeps the edge-tts behaviour.
ENGINE = os.environ.get("TTS_ENGINE", "edge").lower()
# Both 3.8 TTS models have the bn-in-podcaster-1 voice and separate free daily
# limits; the second is used once the first is used up for the day.
GEMINI_MODELS = [m.strip() for m in os.environ.get(
    "GEMINI_TTS_MODELS", "gemini-3.8-flash-tts,gemini-3.8-flash-lite-tts").split(",") if m.strip()]
GEMINI_CHARS = int(os.environ.get("GEMINI_CHARS", "4000"))
GEMINI_BYTES_PER_SEC = 64000 / 8  # clips are encoded as 64 kbit/s CBR mp3
CACHE_DIR = ROOT / ".cache/gemini-tts"  # finished request clips; lets big items span days
VOICE = os.environ.get("TTS_VOICE", "bn-in-podcaster-1" if ENGINE == "gemini" else "bn-BD-PradeepNeural")
RATE = os.environ.get("TTS_RATE", "+0%")
SEGMENT_MODE = os.environ.get("TTS_SEGMENT", "sentence").lower()
MAX_BYTES = 4500
MIN_SEG_CHARS = 30
MAX_CHARS = int(os.environ.get("TTS_MAX_CHARS", "100000"))
CONCURRENCY = int(os.environ.get("TTS_CONCURRENCY", "4"))
# edge-tts default output is audio-24khz-48kbitrate-mono-mp3 (48 kbit/s CBR),
# so audio bytes are proportional to duration. The player rescales to the real
# duration on load, so proportional timing is all we need.
BYTES_PER_SEC = 48000 / 8  # 6000

DRY = "--dry" in sys.argv
SHOW = "--show" in sys.argv


def _arg(name, default=None):
    if name in sys.argv:
        i = sys.argv.index(name)
        if i + 1 < len(sys.argv):
            return sys.argv[i + 1]
    return default


ONLY = _arg("--only")                # only process keys containing this substring
NO_PRUNE = "--no-prune" in sys.argv   # don't delete stale files (for parallel workers)
MANIFEST_OUT = _arg("--manifest-out")  # write manifest to this file instead of the main one


def log(*a):
    print("[tts]", *a)


# ---- frontmatter + markdown -> speech text ---------------------------------

def parse_frontmatter(raw: str):
    m = re.match(r"^---\r?\n(.*?)\r?\n---\r?\n?(.*)$", raw, re.S)
    if not m:
        return {}, raw
    data = {}
    for line in m.group(1).splitlines():
        km = re.match(r"^([A-Za-z0-9_]+):\s*(.*)$", line)
        if km:
            data[km.group(1)] = km.group(2).strip().strip("\"'")
    return data, m.group(2)


def _strip_underscores(s: str) -> str:
    def repl(mt):
        i = mt.start()
        before = s[i - 1] if i > 0 else ""
        after = s[mt.end()] if mt.end() < len(s) else ""
        wb = bool(before) and bool(re.match(r"[0-9A-Za-z]", before))
        wa = bool(after) and bool(re.match(r"[0-9A-Za-z]", after))
        return mt.group(0) if (wb and wa) else ""
    return re.sub(r"_+", repl, s)


def md_to_speech(md: str) -> str:
    t = md or ""
    t = re.sub(r"```.*?```", "\n\n", t, flags=re.S)
    t = re.sub(r"~~~.*?~~~", "\n\n", t, flags=re.S)
    t = re.sub(r"!\[[^\]]*\]\([^)]*\)", " ", t)
    t = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", t)
    t = re.sub(r"`([^`]*)`", r"\1", t)
    t = re.sub(r"<[^>]+>", " ", t)
    t = re.sub(r"^(#{1,6}[ \t].+)$", r"\n\1\n", t, flags=re.M)
    t = re.sub(r"^([ \t]*(?:[-*+]|\d+\.)[ \t]+.+)$", r"\n\1\n", t, flags=re.M)
    t = re.sub(r"^#{1,6}\s+", "", t, flags=re.M)
    t = re.sub(r"^>\s?", "", t, flags=re.M)
    t = re.sub(r"^\s*\|?[\s:|-]+\|?\s*$", " ", t, flags=re.M)
    t = t.replace("|", ", ")
    t = re.sub(r"^\s*([-*_])\1{2,}\s*$", " ", t, flags=re.M)
    t = re.sub(r"^\s*[-*+]\s+", "", t, flags=re.M)
    t = re.sub(r"^\s*\d+\.\s+", "", t, flags=re.M)
    t = re.sub(r"\*\*|\*|~~", "", t)
    t = _strip_underscores(t)
    t = re.sub(r"\\([\\`*_{}\[\]()#+.!>~-])", r"\1", t)
    t = re.sub(r"[ \t]+\n", "\n", t)
    t = re.sub(r"[ \t]+", " ", t)
    t = re.sub(r"\n{3,}", "\n\n", t)
    return t.strip()


# ---- segmentation ----------------------------------------------------------

def blen(s: str) -> int:
    return len(s.encode("utf-8"))


def hard_split(s: str):
    out, cur = [], ""
    for ch in s:
        if blen(cur + ch) > MAX_BYTES:
            if cur:
                out.append(cur)
            cur = ch
        else:
            cur += ch
    if cur:
        out.append(cur)
    return out


def segment_text(text: str):
    segments = []
    for para in re.split(r"\n{2,}", text):
        p = para.strip()
        if not p:
            continue
        if SEGMENT_MODE == "paragraph":
            segments.extend(hard_split(p) if blen(p) > MAX_BYTES else [p])
            continue
        sentences = [x.strip() for x in re.split(r"(?<=[।.!?])\s+", p) if x.strip()]
        cur = ""
        for s in sentences:
            for part in (hard_split(s) if blen(s) > MAX_BYTES else [s]):
                if not cur:
                    cur = part
                    continue
                cand = cur + " " + part
                if len(cur) < MIN_SEG_CHARS and blen(cand) <= MAX_BYTES:
                    cur = cand
                else:
                    segments.append(cur)
                    cur = part
        if cur:
            segments.append(cur)
    return segments


def group_segments(segments, max_chars):
    """Pack consecutive segments (joined by spaces) into groups of <= max_chars.
    Gemini's free tier counts requests, so one request carries many sentences."""
    groups, cur = [], []
    for seg in segments:
        if cur and len(" ".join(cur + [seg])) > max_chars:
            groups.append(cur)
            cur = []
        cur.append(seg)
    if cur:
        groups.append(cur)
    return groups


def spread_timing(segments, duration, start):
    """Gemini returns one clip per request with no word timestamps, so each
    sentence's share of the clip is estimated from its length (the player only
    needs approximate karaoke timing)."""
    total = sum(len(s) for s in segments) or 1
    timed, t = [], start
    for seg in segments:
        d = duration * len(seg) / total
        timed.append({"text": seg, "t": round(t, 3), "d": round(d, 3)})
        t += d
    return timed


def is_daily_quota(error_body):
    """Per-minute limits pass after a short wait; the per-day one does not."""
    return "PerDay" in error_body


DAILY_REQUESTS = 10 * len(GEMINI_MODELS)  # free tier: 10/day per model, per project


def _pct(done, total):
    return f"{round(100 * done / total) if total else 100}%"


def render_tracker(rows, requests_left, history, today, daily=DAILY_REQUESTS):
    """Markdown progress block. rows = [(key, on_gemini)] in generation order,
    history = {date: items moved to Gemini that day}."""
    sections = {}
    for key, done in rows:
        kind, rest = key.split(":", 1)
        name = f"Journey: {rest.rsplit(':', 1)[0]}" if kind == "jstep" else "Blogs"
        sections.setdefault(name, [0, 0])[0 if done else 1] += 1
    total, gem = len(rows), sum(1 for _, d in rows if d)
    nxt = next((k for k, d in rows if not d), None)
    days = -(-requests_left // daily)
    out = [
        f"_Auto-updated by `scripts/generate_audio.py` (TTS_ENGINE=gemini). Last run: {today}._",
        "",
        f"**Overall: {gem} / {total} items on Gemini ({_pct(gem, total)})**"
        f" · still edge-tts: {total - gem}",
        "",
        f"~{requests_left} requests left (~{days} day{'s' if days != 1 else ''} at {daily}/day)",
        "",
        f"Next up: `{nxt}`" if nxt else "**All audio is on the Gemini voice.**",
        "",
        "| Section | Gemini | Edge | Total | Done |",
        "|---|---|---|---|---|",
    ]
    for name, (g, e) in sections.items():
        out.append(f"| {name} | {g} | {e} | {g + e} | {_pct(g, g + e)} |")
    out += ["", "### Daily history", "", "| Date | Items moved to Gemini |", "|---|---|"]
    out += [f"| {d} | {n} |" for d, n in sorted(history.items(), reverse=True)] or ["| — | 0 |"]
    return "\n".join(out)


TRACKER_START, TRACKER_END = "<!-- AUTO:START -->", "<!-- AUTO:END -->"
TRACKER_TEMPLATE = f"""# Gemini Bangla audio migration tracker

Goal: every narration clip (journeys first, then blogs) moves from the edge-tts
voice to the Gemini Bangla voice (`gemini-3.8-flash-tts`, then `gemini-3.8-flash-lite-tts`; voice `bn-in-podcaster-1`),
free tier only. A clip not yet redone keeps its edge-tts audio.

## Progress

{TRACKER_START}
{TRACKER_END}

## Next steps

Claude: read this file at the start of every session, continue from the first
unchecked step, and record what you did or improved below.

- [ ] Check the latest "Daily Gemini Bangla audio" workflow run on GitHub; fix failures.
- [ ] Keep the free tier: never link billing, never add API keys/projects to get more quota.

## Notes / improvement log
"""


def splice_tracker(existing, auto):
    """Replace only the auto-generated block; hand-written notes are kept."""
    text = existing if existing and TRACKER_START in existing else TRACKER_TEMPLATE
    head, rest = text.split(TRACKER_START, 1)
    return f"{head}{TRACKER_START}\n{auto}\n{TRACKER_END}{rest.split(TRACKER_END, 1)[1]}"


# ---- collect items ---------------------------------------------------------

def list_files(d: Path, exts):
    return sorted(p for p in d.rglob("*") if p.suffix in exts) if d.exists() else []


def _audio_flag(v):
    if v is True or v == "true":
        return True
    if v is False or v == "false":
        return False
    return None


def collect_blog():
    items = []
    for f in list_files(BLOG_DIR, {".md", ".mdx"}):
        data, body = parse_frontmatter(f.read_text(encoding="utf-8"))
        slug = str(f.relative_to(BLOG_DIR)).rsplit(".", 1)[0]
        title = data.get("title", "")
        text = "।\n\n".join(x for x in [title, md_to_speech(body)] if x)
        items.append({
            "key": f"blog:{slug}", "draft": str(data.get("draft")) == "true",
            "text": text, "audio": _audio_flag(data.get("audio")),
        })
    return items


def collect_journey():
    # Journeys are enormous, so each STEP becomes its own small audio clip
    # (key jstep:<slug>:<index>) — keeps files tiny and under GitHub's 100MB
    # limit, and lets a listener play just the step they're reading.
    items = []
    for f in list_files(JOURNEY_DIR, {".json"}):
        data = json.loads(f.read_text(encoding="utf-8"))
        slug = str(f.relative_to(JOURNEY_DIR)).rsplit(".", 1)[0]
        draft = data.get("draft") is True
        jaudio = _audio_flag(data.get("audio"))
        for i, step in enumerate(data.get("steps", [])):
            parts = [step.get("levelTitle", ""), step.get("title", "")]
            if step.get("description"):
                parts.append(md_to_speech(step["description"]))
            text = "।\n\n".join(x for x in parts if x)
            items.append({
                "key": f"jstep:{slug}:{i}", "draft": draft,
                "text": text,
                # Per-step clips are small, so they are never over the size cap;
                # force them on unless the journey explicitly sets audio:false.
                "audio": True if jaudio is not False else False,
            })
    return items


def key_hash(key: str) -> str:
    return hashlib.sha1(key.encode("utf-8")).hexdigest()[:16]


def content_hash(text: str) -> str:
    return hashlib.sha256(f"{VOICE}|{RATE}|{SEGMENT_MODE}|{text}".encode("utf-8")).hexdigest()


# ---- synthesis (edge-tts) --------------------------------------------------

async def synth_segment(edge_tts, sem, text, tries=4) -> bytes:
    # Nothing speakable (punctuation/symbols/commas only) -> no audio needed.
    if not re.search(r"\w", text, re.UNICODE):
        return b""
    async with sem:
        last_err = None
        for attempt in range(tries):
            try:
                audio = bytearray()
                comm = edge_tts.Communicate(text, VOICE, rate=RATE)
                async for chunk in comm.stream():
                    if chunk["type"] == "audio":
                        audio.extend(chunk["data"])
                # edge-tts can return no audio for odd fragments; treat as silence.
                return bytes(audio)
            except Exception as err:  # noqa
                if "No audio" in str(err) or "NoAudioReceived" in type(err).__name__:
                    return b""  # unspeakable fragment — skip, don't fail the post
                last_err = err
                if attempt == tries - 1:
                    break
                await asyncio.sleep(0.8 * (2 ** attempt))
        raise RuntimeError(f"synthesis failed: {last_err}")


async def synth_item(edge_tts, segments):
    sem = asyncio.Semaphore(CONCURRENCY)
    done = {"n": 0}

    async def one(i, seg):
        buf = await synth_segment(edge_tts, sem, seg)
        done["n"] += 1
        sys.stdout.write(f"    {done['n']}/{len(segments)}\r")
        sys.stdout.flush()
        return i, buf

    results = await asyncio.gather(*(one(i, s) for i, s in enumerate(segments)))
    results.sort(key=lambda x: x[0])
    sys.stdout.write(" " * 24 + "\r")
    return [b for _, b in results]


# ---- synthesis (Gemini) ----------------------------------------------------

class DailyQuotaExceeded(Exception):
    pass


def pick_model(models, exhausted):
    """Each TTS model has its own free daily limit; use them in order."""
    return next((m for m in models if m not in exhausted), None)


EXHAUSTED_MODELS = set()


def gemini_pcm(text, tries=6) -> bytes:
    """One request on the first model with free quota left today → raw PCM."""
    while True:
        model = pick_model(GEMINI_MODELS, EXHAUSTED_MODELS)
        if model is None:
            raise DailyQuotaExceeded("every model's free daily limit is used up")
        try:
            return gemini_request(model, text, tries)
        except DailyQuotaExceeded:
            log(f"    {model}: free daily limit reached, switching model")
            EXHAUSTED_MODELS.add(model)


def gemini_request(model, text, tries) -> bytes:
    """One Gemini TTS request → raw 16-bit 24 kHz mono PCM."""
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    body = json.dumps({
        "contents": [{"role": "user", "parts": [{"text": text}]}],
        "generationConfig": {
            "responseModalities": ["AUDIO"],
            "responseFormat": {"audio": {"mimeType": "AUDIO_L16", "sampleRate": 24000}},
            "speechConfig": {"voiceConfig": {"voice": VOICE}},
        },
    }).encode("utf-8")
    headers = {"x-goog-api-key": os.environ["GEMINI_API_KEY"], "Content-Type": "application/json"}
    for attempt in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, body, headers), timeout=600) as r:
                data = json.load(r)
            return base64.b64decode(data["candidates"][0]["content"]["parts"][0]["inlineData"]["data"])
        except urllib.error.HTTPError as e:
            msg = e.read().decode("utf-8", "replace")
            if e.code == 429 and is_daily_quota(msg):
                raise DailyQuotaExceeded(msg) from None
            if e.code in (429, 500, 503) and attempt < tries - 1:
                log(f"    Gemini {e.code}, waiting 65s (try {attempt + 1}/{tries})")
                time.sleep(65)
                continue
            raise RuntimeError(f"Gemini TTS {e.code}: {msg[:400]}") from None
    raise RuntimeError("Gemini TTS: out of retries")


def pcm_to_mp3(pcm: bytes, out: Path):
    """64 kbit/s CBR mp3 with no Xing/ID3 header, so clips can be concatenated."""
    tmp = out.with_suffix(".tmp")
    if shutil.which("ffmpeg"):
        cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "s16le", "-ar", "24000", "-ac", "1",
               "-i", "pipe:0", "-b:a", "64k", "-write_xing", "0", "-id3v2_version", "0",
               "-f", "mp3", str(tmp)]
    else:  # GStreamer fallback (no ffmpeg on the dev machine)
        cmd = ["gst-launch-1.0", "-q", "fdsrc", "fd=0", "!", "rawaudioparse", "format=pcm",
               "pcm-format=s16le", "sample-rate=24000", "num-channels=1", "!", "audioconvert",
               "!", "lamemp3enc", "target=bitrate", "bitrate=64", "cbr=true", "!", "filesink",
               f"location={tmp}"]
    subprocess.run(cmd, input=pcm, check=True, capture_output=True)
    tmp.rename(out)


def gemini_item(segments):
    """→ (mp3 bytes, timed segments, duration). Each request's clip is cached,
    so an item interrupted by the daily limit resumes where it stopped."""
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    groups = group_segments(segments, GEMINI_CHARS)
    audio, timed, t = bytearray(), [], 0.0
    for n, group in enumerate(groups, 1):
        text = " ".join(group)
        if not re.search(r"\w", text, re.UNICODE):
            timed += spread_timing(group, 0.0, t)
            continue
        clip = CACHE_DIR / (hashlib.sha256(f"{VOICE}|{text}".encode("utf-8")).hexdigest()[:24] + ".mp3")
        if not clip.exists():
            log(f"    request {n}/{len(groups)} ({len(text):,} chars)")
            pcm_to_mp3(gemini_pcm(text), clip)
        buf = clip.read_bytes()
        d = len(buf) / GEMINI_BYTES_PER_SEC
        timed += spread_timing(group, d, t)
        audio += buf
        t += d
    return bytes(audio), timed, t


def write_tracker(items, manifest):
    rows, left = [], 0
    for it in items:
        if it["audio"] is False or (it["audio"] is not True and len(it["text"]) > MAX_CHARS):
            continue
        done = manifest.get(it["key"], {}).get("hash") == content_hash(it["text"])
        rows.append((it["key"], done))
        if not done:
            left += len(group_segments(segment_text(it["text"]), GEMINI_CHARS))
    history = Counter(v["generatedAt"][:10] for v in manifest.values()
                      if v.get("voice") == VOICE and v.get("generatedAt"))
    old = TRACKER_PATH.read_text(encoding="utf-8") if TRACKER_PATH.exists() else None
    auto = render_tracker(rows, left, dict(history), time.strftime("%Y-%m-%d", time.gmtime()))
    TRACKER_PATH.write_text(splice_tracker(old, auto), encoding="utf-8")
    log(f"Tracker updated: {TRACKER_PATH.relative_to(ROOT)}")


# ---- main ------------------------------------------------------------------

def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    manifest_path = Path(MANIFEST_OUT) if MANIFEST_OUT else MANIFEST_PATH
    manifest = {}
    if manifest_path.exists():
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        except Exception:
            manifest = {}

    edge_tts = None
    if ENGINE == "gemini" and not DRY and not os.environ.get("GEMINI_API_KEY"):
        log("GEMINI_API_KEY is not set (put it in .env).")
        sys.exit(1)
    if not DRY and ENGINE != "gemini":
        try:
            import edge_tts as _e
            edge_tts = _e
        except ImportError:
            log("edge-tts is not installed. Set it up (free, no account):")
            log("  python3 -m venv .venv && .venv/bin/pip install edge-tts")
            log("Then run `npm run audio` again. (Use --dry to preview without it.)")
            sys.exit(1)

    # Journeys first, then blogs (Gemini's daily limit works through them in this order).
    items = [it for it in (collect_journey() + collect_blog()) if not it["draft"] and it["text"]]
    if ONLY:
        items = [it for it in items if ONLY in it["key"]]
    seen, generated, skipped, too_large, total_chars, failed = set(), 0, 0, 0, 0, 0
    quota_hit, waiting = False, 0

    for item in items:
        chars = len(item["text"])
        if item["audio"] is False:
            continue
        if item["audio"] is not True and chars > MAX_CHARS:
            log(f"SKIP {item['key']} — {chars:,} chars > cap {MAX_CHARS:,}. "
                f'Add "audio": true (or raise TTS_MAX_CHARS) to force.')
            too_large += 1
            continue
        seen.add(item["key"])

        segments = segment_text(item["text"])
        chash = content_hash(item["text"])
        h = key_hash(item["key"])
        mp3_file, json_file = f"audio/{h}.mp3", f"audio/{h}.json"
        mp3_path = ROOT / "public" / mp3_file

        existing = manifest.get(item["key"])
        if (existing and existing.get("hash") == chash and mp3_path.exists()
                and (ROOT / "public" / json_file).exists()):
            skipped += 1
            continue
        if quota_hit:
            waiting += 1  # keeps its current audio until a later run
            continue

        total_chars += chars
        if DRY:
            mx = max((blen(s) for s in segments), default=0)
            log(f"DRY {item['key']} — {chars:,} chars, {len(segments)} segment(s), "
                f"largest {mx} bytes {'OK' if mx <= 5000 else 'OVER LIMIT!'}")
            if SHOW:
                print("  preview:", " | ".join(segments[:3])[:220])
            generated += 1
            continue

        log(f"Generating: {item['key']} — {len(segments)} segments, {chars:,} chars")
        try:
            if ENGINE == "gemini":
                audio, timed, t = gemini_item(segments)
            else:
                buffers = asyncio.run(synth_item(edge_tts, segments))
                timed, t = [], 0.0
                audio = bytearray()
                for buf, seg in zip(buffers, segments):
                    d = len(buf) / BYTES_PER_SEC
                    timed.append({"text": seg, "t": round(t, 3), "d": round(d, 3)})
                    audio.extend(buf)
                    t += d
            mp3_path.write_bytes(bytes(audio))
            (ROOT / "public" / json_file).write_text(json.dumps(
                {"voice": VOICE, "rate": RATE, "computedDuration": round(t, 3),
                 "segments": timed}, ensure_ascii=False), encoding="utf-8")
            manifest[item["key"]] = {
                "file": mp3_file, "segmentsFile": json_file, "hash": chash,
                "chars": chars, "segments": len(timed), "voice": VOICE,
                "generatedAt": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            }
            generated += 1
            if ENGINE == "gemini":
                shutil.rmtree(CACHE_DIR, ignore_errors=True)  # item done; its clips aren't needed
        except DailyQuotaExceeded:
            log("Gemini free-tier daily limit reached — stopping; the next run continues from here.")
            quota_hit, waiting = True, waiting + 1
            continue
        except Exception as e:  # noqa
            print(f"[tts] FAILED for {item['key']}: {e}", file=sys.stderr)
            failed += 1
            continue

    if not DRY:
        if not NO_PRUNE and not ONLY:
            for key in list(manifest.keys()):
                if key not in seen:
                    for fn in (manifest[key].get("file"), manifest[key].get("segmentsFile")):
                        if fn and (ROOT / "public" / fn).exists():
                            (ROOT / "public" / fn).unlink()
                    del manifest[key]
        manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
                                 encoding="utf-8")
        if ENGINE == "gemini" and not ONLY:
            write_tracker(items, manifest)

    log(f"{'[dry-run] ' if DRY else ''}Done. generated={generated}, unchanged={skipped}, "
        f"over-cap={too_large}, failed={failed}, audio-items={len(seen)}, "
        f"chars this run={total_chars:,} (engine={ENGINE}, voice={VOICE})"
        + (f", waiting for tomorrow={waiting}" if quota_hit else ""))
    if failed:
        log(f"{failed} item(s) failed — re-run `npm run audio` to retry just those.")
        sys.exit(1)


if __name__ == "__main__":
    main()
