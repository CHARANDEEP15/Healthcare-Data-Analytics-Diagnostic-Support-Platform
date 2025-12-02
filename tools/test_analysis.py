"""
Smoke tests for chat and image analysis using GeminiService.
Runs both text and image analysis using local stub/fallback when Gemini is unavailable.
"""
import sys, os
from io import BytesIO
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

# Force stub mode for deterministic local testing unless user explicitly disables
os.environ.setdefault('GEMINI_USE_STUB', '1')

from utils.gemini_service import GeminiService
from PIL import Image, ImageDraw
import json

svc = GeminiService()

print('=== Test: Text Response ===')
try:
    txt = svc.generate_text_response('What are common symptoms of eczema?')
    print('Text response (truncated):')
    print(txt[:1000])
except Exception as e:
    print('Text test failed:', e)

print('\n=== Test: Image Analysis (skin-like image) ===')
# create a simple synthetic skin-like image: light skin color with a red patch
img = Image.new('RGB', (256, 256), color=(240, 200, 180))
d = ImageDraw.Draw(img)
d.ellipse((80, 60, 176, 156), fill=(200, 30, 40))
buf = BytesIO()
img.save(buf, format='JPEG')
skin_bytes = buf.getvalue()

try:
    cls = svc.classify_image(skin_bytes)
    print('Classified as:', cls)
    analysis = svc.analyze_skin_image(skin_bytes, user_message='2 weeks of itching', modality=cls)
    try:
        parsed = json.loads(analysis)
        print('Report source:', parsed.get('source'))
        print('Summary:', parsed.get('summary'))
        print('Top conditions:')
        for c in parsed.get('conditions', []):
            print(' -', c.get('name'), c.get('confidence'))
    except Exception:
        print('Raw analysis:', analysis)
except Exception as e:
    print('Image (skin) test failed:', e)

print('\n=== Test: Image Analysis (eye-like image) ===')
# synthetic eye-like: white background with a dark pupil and bright sclera area
img2 = Image.new('RGB', (256, 256), color=(255, 255, 255))
d2 = ImageDraw.Draw(img2)
d2.ellipse((90, 100, 166, 176), fill=(40, 40, 40))  # pupil
# small white highlight
d2.ellipse((116, 116, 124, 124), fill=(250, 250, 250))
buf2 = BytesIO()
img2.save(buf2, format='JPEG')
eye_bytes = buf2.getvalue()

try:
    cls2 = svc.classify_image(eye_bytes)
    print('Classified as:', cls2)
    analysis2 = svc.analyze_skin_image(eye_bytes, user_message='Redness and watering', modality=cls2)
    try:
        parsed2 = json.loads(analysis2)
        print('Report source:', parsed2.get('source'))
        print('Summary:', parsed2.get('summary'))
        print('Top conditions:')
        for c in parsed2.get('conditions', []):
            print(' -', c.get('name'), c.get('confidence'))
    except Exception:
        print('Raw analysis:', analysis2)
except Exception as e:
    print('Image (eye) test failed:', e)

print('\n=== Tests complete ===')
