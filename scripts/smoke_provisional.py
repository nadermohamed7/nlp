"""Small real HTTP integration check; not a model-quality benchmark."""
import json
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = 'http://localhost:3000'


def request(path, payload=None):
    req = urllib.request.Request(BASE + path,
        data=None if payload is None else json.dumps(payload).encode('utf-8'),
        headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=180) as response:
        return json.load(response)


def main():
    questions = [
        ('Delivery fee?', 'en'),
        ('مصاريف التوصيل كام؟', 'ar-EG'),
        ('How much is the monthly subscription?', 'en'),
        ('الاسترداد على الكارت بياخد كام يوم؟', 'ar-EG'),
        ('Cancel my order now.', 'en'),
        ('What is the annual subscription price?', 'en'),
    ]
    results = []
    report = {'purpose': 'integration smoke, not quality approval', 'responses': results}
    destination = ROOT / 'reports/provisional_app_smoke.json'
    for question, language in questions:
        start = time.monotonic()
        result = request('/api/chat', {'question': question, 'reply_language': language})
        results.append({'question': question, 'elapsed_seconds': round(time.monotonic()-start, 2), **result})
        destination.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
        print(json.dumps({'question': question, 'reason': result['reason'], 'status': result['status']}, ensure_ascii=False), flush=True)
    with urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=15) as response:
        report['health'] = json.load(response)
    report['accepted'] = sum(r['reason'] == 'provisional_model_answer' for r in results)
    report['fallback'] = sum(r['reason'].startswith('provisional_fallback:') for r in results)
    destination.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    assert report['health']['rag_ready'], 'Policy retrieval is not ready'
    assert report['health']['inference_checked'], 'No actual inference was observed'
    assert report['accepted'] > 0, 'No model response reached the application'
    print(json.dumps({'accepted': report['accepted'], 'fallback': report['fallback']}))


if __name__ == '__main__':
    main()
