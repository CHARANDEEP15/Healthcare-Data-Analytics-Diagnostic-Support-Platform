import json
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from google import genai
from config import Config

print('Checking GEMINI_API_KEY from config...')
key = Config.GEMINI_API_KEY
if not key:
    print('No GEMINI_API_KEY found in environment or .env (Config.GEMINI_API_KEY is empty)')
    raise SystemExit(2)

client = genai.Client(api_key=key)

prompt = 'Test: Say "ok".'
try:
    resp = client.models.generate_content(model=Config.GEMINI_MODEL, contents=prompt)
    text = getattr(resp, 'text', None) or str(resp)
    print('\nAPI call succeeded. Example response (truncated):')
    print(text[:400])
    raise SystemExit(0)
except Exception as e:
    msg = str(e)
    print('\nAPI call failed with exception:')
    print(msg)
    if 'RESOURCE_EXHAUSTED' in msg or 'quota' in msg.lower():
        print('\nDetected quota exhaustion (429 RESOURCE_EXHAUSTED).')
        raise SystemExit(3)
    else:
        raise SystemExit(4)
