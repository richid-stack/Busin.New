import json,os,base64,urllib.request,urllib.error,glob,time
for v in ('male','female'):
    parts=[{"text":"Transcribe each numbered clip exactly as spoken, one line each as 'number: words'. Do not fix or complete anything."}]
    for i,f in enumerate(sorted(glob.glob(f'clips/{v}-*.wav'))):
        parts+=[{"text":f"clip {i}"},{"inlineData":{"mimeType":"audio/wav","data":base64.b64encode(open(f,'rb').read()).decode()}}]
    for m in ('gemini-flash-latest','gemini-flash-lite-latest','gemini-3.8-flash','gemini-2.5-flash'):
        try:
            r=urllib.request.urlopen(urllib.request.Request(f"https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent",json.dumps({"contents":[{"parts":parts}]}).encode(),{"x-goog-api-key":os.environ['GEMINI_API_KEY'],"Content-Type":"application/json"}),timeout=300)
            print(f'== {v} ({m})'); print(''.join(p.get('text','') for p in json.load(r)['candidates'][0]['content']['parts'])); break
        except urllib.error.HTTPError as e: print(v,m,e.code); time.sleep(20)
