"""Polite downloads: one request at a time per site, a pause between them, retries with longer waits."""
import re, socket, time
import requests

_real = socket.getaddrinfo
socket.getaddrinfo = lambda host, port, family=0, *a, **k: _real(host, port, socket.AF_INET, *a, **k)  # IPv6 hangs on some networks

AGENT = {'User-Agent': 'import-gap-pipeline/1.0'}
PAUSE = 1.0
session = requests.Session()
session.headers.update(AGENT)
_last = {}


class SourceDown(Exception):
    pass


def call(url, body=None, tries=4, timeout=90):
    host, why = url.split('/')[2], ''
    for n in range(tries):
        wait = PAUSE - (time.time() - _last.get(host, 0))
        if wait > 0:
            time.sleep(wait)
        try:
            r = session.post(url, json=body, timeout=timeout) if body else session.get(url, timeout=timeout)
            if r.status_code == 200:
                return r
            why = f'answered {r.status_code}'
            if r.status_code in (400, 404):
                why += ': ' + re.sub(r'<[^>]+>', ' ', r.text).strip()[:300]
                break
        except requests.RequestException as e:
            why = type(e).__name__
        finally:
            _last[host] = time.time()
        time.sleep(3 * 2 ** n)
    raise SourceDown(f'{host} {why} (try {n + 1})')


EUROSTAT = 'https://ec.europa.eu/eurostat/api/comext/dissemination'


def eurostat_csv(key, start, end):
    """Eurostat answers big questions later: it gives a ticket, and we collect the answer when it is ready."""
    url = f'{EUROSTAT}/sdmx/2.1/data/DS-059341/{key}?startPeriod={start}&endPeriod={end}&format=SDMX-CSV'
    r = call(url)
    if r.content[:5] != b'<?xml':
        return url, r.content
    ticket = re.search(rb'<id>([^<]+)</id>', r.content)
    if not ticket:
        raise SourceDown(f'ec.europa.eu gave no data: {r.text[:200]}')
    ticket = ticket[1].decode()
    for n in range(60):
        time.sleep(min(2 + n, 10))
        state = re.search(r'status>([A-Z_]+)<', call(f'{EUROSTAT}/1.0/async/status/{ticket}').text)
        if state and state[1] == 'AVAILABLE':
            return url, call(f'{EUROSTAT}/1.0/async/data/{ticket}', timeout=300).content
        if state and state[1] in ('EXPIRED', 'UNKNOWN_REQUEST', 'FAILED'):
            raise SourceDown(f'ec.europa.eu ticket {state[1]}')
    raise SourceDown('ec.europa.eu ticket never became ready')
