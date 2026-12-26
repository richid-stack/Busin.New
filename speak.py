import json, os, base64, time, wave, urllib.request, urllib.error
lines=json.load(open('lines.json'))
os.makedirs('out',exist_ok=True)
CAST={'v':('Puck',"A fast talking, smooth salesman character in an animated film. Expressive and theatrical. Read every line with a long pause between lines."),
      'a':('Kore',"A calm, sharp young businesswoman character in an animated film. Dry wit, confident, unhurried. Read every line with a long pause between lines.")}
for who,(voice,style) in CAST.items():
    text=' <long pause> '.join(t for w,t in lines if w==who)
    for model in ('gemini-2.5-flash-preview-tts',):
        body={"contents":[{"role":"user","parts":[{"text":"Say this as "+style.split(".")[0].lower()+", pausing clearly between sentences:\n"+text.replace(" <long pause> ","\n\n")}]}],
              "generationConfig":{"responseModalities":["AUDIO"],"speechConfig":{"voiceConfig":{"voice":voice}}}}
        req=urllib.request.Request(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
            json.dumps(body).encode(),{"x-goog-api-key":os.environ['GEMINI_API_KEY'],"Content-Type":"application/json"})
        try: d=json.load(urllib.request.urlopen(req,timeout=300))['candidates'][0]['content']['parts'][0]['inlineData']
        except urllib.error.HTTPError as e:
            print(who,model,e.code,e.read().decode()[:600]); time.sleep(30); continue
        raw=base64.b64decode(d['data']); print(who,model,len(raw))
        if raw[:4]==b'RIFF': open(f'out/{who}.wav','wb').write(raw)
        else:
            w=wave.open(f'out/{who}.wav','wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(24000); w.writeframes(raw); w.close()
        break
assert len(os.listdir('out'))==2,'voice missing'
