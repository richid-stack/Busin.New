import json, os, base64, time, wave, urllib.request, urllib.error
lines=json.load(open('lines.json'))
os.makedirs('out',exist_ok=True)
CAST={'k':('Charon',"a wealthy older American man with a deep dry confident voice, deadpan and very funny without ever laughing, natural American pace"),
      'a':('Kore',"a lively young American woman interviewing him on a podcast, curious and warm")}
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
