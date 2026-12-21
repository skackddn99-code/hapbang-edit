import os, sys, time
from google import genai
c = genai.Client(api_key=os.environ["GEMINI_API_KEY"].strip())
for k in range(40):
    try:
        c.models.generate_content(model="gemini-3.8-flash", contents="hi"); print("quota ok after", k * 10, "min", flush=True); sys.exit(0)
    except Exception as e:
        print("wait", str(e)[:40], flush=True); time.sleep(600)
sys.exit(1)
