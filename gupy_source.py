import json
import time
import urllib.parse
import urllib.request

BASE = "https://portal.gupy.io/api/job-search/jobs"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125 Safari/537.36"


def _get(url, timeout=25):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8", "replace"))


def buscar(termo, workplace_types, limite=30, max_offset=120, pausa=0.4):
    wp = ",".join(workplace_types) if workplace_types else ""
    out, offset = [], 0
    page = min(50, max(10, limite))
    while offset <= max_offset:
        params = {"jobName": termo, "limit": page, "offset": offset}
        if wp:
            params["workplaceType"] = wp
        url = BASE + "?" + urllib.parse.urlencode(params, safe=",")
        try:
            data = _get(url)
        except Exception as e:
            print(f"    [gupy] erro '{termo}' offset={offset}: {e}")
            break
        rows = data.get("data", [])
        if not rows:
            break
        out.extend(rows)
        total = (data.get("pagination") or {}).get("total", 0)
        offset += page
        if offset >= total or len(out) >= limite + 30:
            break
        time.sleep(pausa)
    return out


def coletar(termos, workplace_types, limite_por_termo=30, max_offset=120):
    vistos = {}
    for t in termos:
        rows = buscar(t, workplace_types, limite=limite_por_termo, max_offset=max_offset)
        for r in rows:
            jid = r.get("id")
            if jid and jid not in vistos:
                vistos[jid] = r
        print(f"    [gupy] '{t}': {len(rows)} vagas (unico: {len(vistos)})")
    return list(vistos.values())
