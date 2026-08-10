import json
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

def load_key():
    for line in Path('.env.local').read_text(encoding='utf-8').splitlines():
        if line.startswith('BESTBLOGS_API_KEY='):
            return line.split('=', 1)[1].strip()
    raise SystemExit('BESTBLOGS_API_KEY is missing')

key = load_key()
endpoints = [
    'https://www.bestblogs.dev/openapi/v2/me',
    'https://api.bestblogs.dev/openapi/v2/me',
    'https://bestblogs.dev/openapi/v2/me',
]
failures=[]
for endpoint in endpoints:
    request = urllib.request.Request(endpoint, headers={'X-API-KEY': key, 'User-Agent': 'AI-Industry-Weekly/1.0'})
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            payload = json.loads(response.read().decode('utf-8'))
            data = payload.get('data') or {}
            safe = {'api_host': urllib.parse.urlparse(endpoint).netloc, 'http_status': response.status, 'success': payload.get('success'), 'plan': data.get('plan') or data.get('subscriptionType'), 'quota': data.get('quota') or data.get('openApiQuota')}
            print(json.dumps(safe, ensure_ascii=False)); raise SystemExit(0)
    except urllib.error.HTTPError as error:
        failures.append({'host':urllib.parse.urlparse(endpoint).netloc,'status':error.code})
    except Exception as error:
        failures.append({'host':urllib.parse.urlparse(endpoint).netloc,'error':type(error).__name__})
print(json.dumps({'success':False,'attempts':failures},ensure_ascii=False)); raise SystemExit(1)
