"""Reads narration/script.txt aloud with Gemini, once per voice. Never prints the key."""
import base64, json, os, sys, time, urllib.error, urllib.request

KEY = os.environ["GEMINI_API_KEY"]
TEXT = open("narration/script.txt", encoding="utf-8").read().strip()
VOICES = {"man": "Charon", "woman": "Sulafat"}
MODELS = ["gemini-3.8-flash-tts", "gemini-3.8-flash-lite-tts"]
STYLE = "calm, confident documentary narrator; unhurried, with a short pause between paragraphs"


def speak(model, voice):
    body = {"model": model,
            "input": [{"type": "user_input", "content": [{"type": "text", "text": TEXT,
                       "annotations": [{"type": "speech_metadata", "style": STYLE}]}]}],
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


ok = 0
for who, voice in VOICES.items():
    for model in MODELS:
        try:
            try:
                audio = speak(model, voice)
            except urllib.error.HTTPError as e:
                if e.code != 429:
                    raise
                time.sleep(65)
                audio = speak(model, voice)
            open("narration/%s.wav" % who, "wb").write(audio)
            print(who, voice, model, len(audio), "bytes")
            ok += 1
            break
        except urllib.error.HTTPError as e:
            print(who, model, "HTTP", e.code, e.read().decode(errors="replace").replace(KEY, "***")[:300])
        except Exception as e:
            print(who, model, type(e).__name__, str(e).replace(KEY, "***")[:200])
sys.exit(0 if ok else 1)
