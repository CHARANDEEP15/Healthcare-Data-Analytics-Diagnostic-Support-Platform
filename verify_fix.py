import requests
import io

# Create a dummy image
from PIL import Image
img = Image.new('RGB', (100, 100), color = 'red')
img_byte_arr = io.BytesIO()
img.save(img_byte_arr, format='JPEG')
img_byte_arr.seek(0)

url = 'http://127.0.0.1:8000/api/analyze'
files = {'file': ('test.jpg', img_byte_arr, 'image/jpeg')}

try:
    response = requests.post(url, files=files)
    print(f"Status Code: {response.status_code}")
    if response.status_code == 200:
        data = response.json()
        analysis = data.get('analysis', {})
        print(f"Description present: {'description' in analysis}")
        print(f"Description value: {analysis.get('description')[:50]}...")
        print(f"Recommendations present: {'recommendations' in analysis}")
        print(f"Recommendations count: {len(analysis.get('recommendations', []))}")
    else:
        print(f"Error: {response.text}")
except Exception as e:
    print(f"Exception: {e}")
