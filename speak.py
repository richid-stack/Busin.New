import json, os, base64, time, wave, urllib.request, urllib.error
lines=json.load(open('lines.json'))
os.makedirs('out',exist_ok=True)
STYLE="American English. A warm, confident, natural product-film narrator talking to one person. Relaxed, unhurried, never salesy."
def call(model,voice,text):
    body={"contents":[{"role":"user","parts":[{"text":text,"speech_metadata":{"style":STYLE}}]}],
          "generationConfig":{"responseModalities":["AUDIO"],"speechConfig":{"voiceConfig":{"voice":voice}}}}
    req=urllib.request.Request(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
        json.dumps(body).encode(),{"x-goog-api-key":os.environ['GEMINI_API_KEY'],"Content-Type":"application/json"})
    return json.load(urllib.request.urlopen(req,timeout=300))['candidates'][0]['content']['parts'][0]['inlineData']
for name,voice in (('male','Charon'),('female','Sulafat')):
    for model in ('gemini-3.8-flash-tts','gemini-3.1-flash-tts-preview','gemini-2.5-pro-preview-tts','gemini-2.5-flash-preview-tts'):
        try:
            d=call(model,voice,' <long pause> '.join(lines))
        except urllib.error.HTTPError as e:
            print(name,model,e.code,e.read().decode()[:600]); time.sleep(30); continue
        raw=base64.b64decode(d['data']); mime=d.get('mimeType','')
        print(name,model,mime,len(raw))
        if raw[:4]==b'RIFF': open(f'out/{name}.wav','wb').write(raw)
        else:
            w=wave.open(f'out/{name}.wav','wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(24000); w.writeframes(raw); w.close()
        open(f'out/{name}.model.txt','w').write(f'{model} {voice}\n'); break
assert os.listdir('out'),'no voice made'
