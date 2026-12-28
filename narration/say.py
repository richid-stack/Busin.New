"""Records each line of narration/clips.json with Gemini, skipping lines already recorded. Never prints the key."""
import base64, hashlib, json, os, re, sys, time, urllib.error, urllib.request

KEY = os.environ["GEMINI_API_KEY"]
VOICES = {"man": "Charon", "woman": "Sulafat"}
MODELS = ["gemini-3.8-flash-tts", "gemini-3.8-flash-lite-tts"]
STYLE = "calm, confident documentary narrator; warm and unhurried"


def speak(model, voice, text, style):
    body = {"model": model,
            "input": [{"type": "user_input", "content": [{"type": "text", "text": text,
                       "annotations": [{"type": "speech_metadata", "style": style}]}]}],
            "response_format": {"type": "audio"},
            "generation_config": {"speech_config": [{"voice": voice}]}}
    req = urllib.request.Request("https://generativelanguage.googleapis.com/v1beta/interactions",
                                 json.dumps(body).encode(), {"x-goog-api-key": KEY, "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=300) as r:
        reply = json.load(r)
    chunks = [c["data"] for s in reply.get("steps", []) for c in s.get("content", []) or [] if c.get("data")]
    if not chunks:
        raise RuntimeError("no audio in reply: " + ",".join(reply))
    return base64.b64decode(chunks[-1])


CLIPS = json.load(open("narration/clips.json", encoding="utf-8"))
os.makedirs("narration/clips", exist_ok=True)


def record(text, voice, models, style):
    for model in models:
        for attempt in range(4):
            try:
                return speak(model, voice, text, style), model
            except urllib.error.HTTPError as e:
                body = e.read().decode(errors="replace").replace(KEY, "***")
                print(model, "HTTP", e.code, body[:300], flush=True)
                if e.code not in (429, 500, 503) or re.search(r"\d+h\d+m", body):      # a daily limit: no point waiting
                    break
                time.sleep(65)
            except Exception as e:
                print(model, type(e).__name__, str(e).replace(KEY, "***")[:200], flush=True)
                break
    return None, None


missing = 0
for c in CLIPS:
    stamp = hashlib.sha256((c["voice"] + c["text"]).encode()).hexdigest()[:8]
    path = "narration/clips/%s_%s" % (c["id"], stamp)
    if os.path.exists(path + ".mp3") or os.path.exists(path + ".wav"):
        continue
    audio, model = record(c["text"], VOICES[c["voice"]], MODELS[::-1] if c.get("lite_first") else MODELS,
                          c.get("style", STYLE))
    if audio is None:
        missing += 1
        continue
    open(path + ".wav", "wb").write(audio)
    print("recorded", c["id"], c["voice"], model, len(audio), flush=True)
    time.sleep(21)
print("missing", missing)
