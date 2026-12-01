import json
import os
import sys
import html
import shutil
import webbrowser
from datetime import datetime

import gupy_source
import filtros
import curriculo_ats
import notificar

BASE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(BASE, "data")
OUT = os.path.join(BASE, "out")
CV_DIR = os.path.join(OUT, "curriculos")
SEEN_PATH = os.path.join(DATA, "seen.json")
QUEUE_PATH = os.path.join(DATA, "fila.json")
PAINEL_PATH = os.path.join(OUT, "painel.html")


def carregar_json(path, default):
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    return default


def salvar_json(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)


def bootstrap():
    for alvo, modelo in [("config.json", "config.example.json"), ("profile.json", "profile.example.json")]:
        pa, pm = os.path.join(DATA, alvo), os.path.join(DATA, modelo)
        if not os.path.exists(pa) and os.path.exists(pm):
            shutil.copy(pm, pa)
            dica = "Edite com seus dados!" if "profile" in alvo else "Ajuste com: python configurar.py"
            print(f"  [setup] criei data/{alvo} a partir do modelo. {dica}")


def _strip_docs(obj):
    if isinstance(obj, dict):
        return {k: _strip_docs(v) for k, v in obj.items() if not str(k).startswith("_")}
    if isinstance(obj, list):
        return [_strip_docs(v) for v in obj]
    return obj


def run(dry=False, abrir=False):
    bootstrap()
    cfg = _strip_docs(carregar_json(os.path.join(DATA, "config.json"), {}))
    profile = carregar_json(os.path.join(DATA, "profile.json"), {})
    seen = set(carregar_json(SEEN_PATH, []))
    fila = carregar_json(QUEUE_PATH, [])

    print(f"== Radar de Estagios — {datetime.now():%Y-%m-%d %H:%M} ==")
    brutas = gupy_source.coletar(cfg["busca"]["termos"], cfg["regras"]["modalidades_aceitas"],
                                 limite_por_termo=cfg["busca"].get("limite_por_termo", 30))
    print(f"  Total bruto unico: {len(brutas)}")

    aprovadas = []
    for raw in brutas:
        res = filtros.avaliar(raw, cfg, profile)
        if res and res["score"] >= cfg["score"]["score_minimo_para_notificar"]:
            aprovadas.append(res)
    aprovadas.sort(key=lambda v: (v["score"], -v["dias"]), reverse=True)
    print(f"  Aprovadas nas regras: {len(aprovadas)}")

    novas = [v for v in aprovadas if v["id"] not in seen]
    print(f"  NOVAS (nunca vistas): {len(novas)}")

    for v in novas:
        try:
            cv_path, alinhadas = curriculo_ats.gerar_docx(profile, v, CV_DIR)
            v["cv"] = os.path.relpath(cv_path, OUT).replace("\\", "/")
            v["skills_alinhadas"] = alinhadas
        except Exception as e:
            print(f"    [cv] erro vaga {v['id']}: {e}")
            v["cv"] = None
        v["adicionada_em"] = datetime.now().strftime("%Y-%m-%d %H:%M")
        v["status"] = "pendente"
        fila.insert(0, v)

    if not dry:
        for v in novas:
            seen.add(v["id"])
        salvar_json(SEEN_PATH, sorted(seen))
        salvar_json(QUEUE_PATH, fila[:120])

    montar_painel(fila[:120], profile)

    if novas and cfg["notificacao"].get("ativar_toast_windows", True) and not dry:
        top = novas[0]
        extra = f" (+{len(novas) - 1})" if len(novas) > 1 else ""
        notificar.toast(f"{len(novas)} vaga(s) nova(s)",
                        f"{top['titulo']} — {top['empresa']}{extra}. Painel pronto para revisar.",
                        PAINEL_PATH)

    print(f"  Painel: {PAINEL_PATH}")
    if abrir:
        try:
            webbrowser.open("file:///" + PAINEL_PATH.replace("\\", "/"))
        except Exception:
            pass
    return novas


def _bloco_texto(titulo, texto):
    if not texto:
        return ""
    linhas = [l.strip(" -•\t") for l in texto.split("\n") if l.strip()]
    itens = "".join(f"<li>{html.escape(l)}</li>" for l in linhas)
    return f'<div class="vsec"><h4>{html.escape(titulo)}</h4><ul>{itens}</ul></div>'


def montar_painel(fila, profile):
    pend = [v for v in fila if v.get("status") == "pendente"]
    cards = []
    for v in fila:
        flags = "".join(f'<span class="flag">{html.escape(f)}</span>' for f in v.get("flags", []))
        cv = v.get("cv")
        cv_btn = (f'<a class="btn ghost" href="{html.escape(cv)}" download>Baixar currículo .docx</a>'
                  if cv else '<span class="muted">sem CV</span>')
        sec = v.get("secoes", {}) or {}
        vaga_html = (_bloco_texto("Sobre a vaga", sec.get("intro", ""))
                     + _bloco_texto("Atividades", sec.get("atividades", ""))
                     + _bloco_texto("Requisitos", sec.get("requisitos", ""))
                     + _bloco_texto("Benefícios", sec.get("beneficios", "")))
        if not vaga_html:
            vaga_html = f'<p>{html.escape(v.get("descricao", ""))}</p>'
        cv_html = curriculo_ats.html_curriculo(profile, v) if cv else ""
        kws = ", ".join(v.get("skills_alinhadas", [])[:10]) or "—"
        vr = "VR ok" if v.get("vr") else "VR ?"
        cards.append(f'''
        <div class="card">
          <div class="top">
            <span class="score">{v['score']}</span>
            <div class="meta">
              <h3>{html.escape(v['titulo'])}</h3>
              <div class="sub">{html.escape(v['empresa'])} · {html.escape(v['cidade'])}/{html.escape(v['estado'])} · {html.escape(v['modalidade'])}</div>
            </div>
          </div>
          <div class="chips">
            <span class="chip nivel">{html.escape(v.get('nivel', 'Vaga'))}</span>
            <span class="chip">Bolsa: {html.escape(v['bolsa_rotulo'])}</span>
            <span class="chip">{vr}</span>
            <span class="chip">Publicada {html.escape(v['publicada_em'])} ({v['dias']}d)</span>
            {f'<span class="chip">Prazo {html.escape(v["prazo"])}</span>' if v.get('prazo') else ''}
            {flags}
          </div>
          <div class="kw"><b>Alinhado ao seu perfil:</b> {html.escape(kws)}</div>
          <div class="actions">
            <a class="btn" href="{html.escape(v['url'])}" target="_blank" rel="noopener">Abrir vaga &amp; candidatar &rarr;</a>
            {cv_btn}
          </div>
          <details class="det"><summary>Ver descrição completa, requisitos e benefícios</summary>
            <div class="vbody">{vaga_html}</div>
          </details>
          <details class="det"><summary>Ver meu currículo ajustado para esta vaga</summary>
            <div class="cvbody">{cv_html}</div>
          </details>
        </div>''')

    gerado = datetime.now().strftime("%d/%m/%Y %H:%M")
    doc = f'''<!doctype html><html lang="pt-br"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Radar de Estagios</title>
<style>
  *{{box-sizing:border-box}}
  body{{font-family:system-ui,Segoe UI,Roboto,sans-serif;margin:0;background:#0f1115;color:#e7e9ee}}
  header{{padding:18px 24px;background:#151823;border-bottom:1px solid #262a38;position:sticky;top:0;z-index:5}}
  h1{{margin:0;font-size:19px}}
  .hint{{color:#9aa3b2;font-size:13px;margin-top:4px}}
  .count{{color:#7fd38a;font-weight:600}}
  .wrap{{max-width:920px;margin:0 auto;padding:18px}}
  .card{{background:#171a24;border:1px solid #262a38;border-radius:12px;padding:16px;margin:12px 0}}
  .top{{display:flex;gap:14px;align-items:flex-start}}
  .score{{background:#2b6cff;color:#fff;font-weight:700;border-radius:9px;padding:6px 10px;font-size:15px;min-width:44px;text-align:center}}
  h3{{margin:0 0 2px;font-size:16px}}
  .sub{{color:#9aa3b2;font-size:13px}}
  .chips{{display:flex;flex-wrap:wrap;gap:6px;margin:10px 0}}
  .chip{{background:#1f2433;border:1px solid #2d3346;color:#c7cdda;font-size:12px;border-radius:999px;padding:3px 10px}}
  .chip.nivel{{background:#15314f;border-color:#2b6cff;color:#8fc0ff;font-weight:600}}
  .flag{{background:#3a2a12;border:1px solid #6b4e1f;color:#f0c475;font-size:12px;border-radius:999px;padding:3px 10px}}
  .kw{{font-size:12.5px;color:#aeb6c6;margin:6px 0 12px}}
  .actions{{display:flex;gap:10px;flex-wrap:wrap;margin-bottom:8px}}
  .btn{{background:#2b6cff;color:#fff;text-decoration:none;padding:9px 14px;border-radius:9px;font-size:14px;font-weight:600}}
  .btn.ghost{{background:transparent;border:1px solid #39405a;color:#c7cdda}}
  .muted{{color:#6b7385;font-size:13px}}
  .det{{border-top:1px solid #262a38;margin-top:8px;padding-top:6px}}
  summary{{cursor:pointer;color:#9fb4e0;font-size:13.5px;padding:6px 0;user-select:none}}
  .vbody{{font-size:13.5px;color:#cdd3df;line-height:1.5}}
  .vsec h4{{margin:12px 0 4px;font-size:13.5px;color:#eaeef6}}
  .vsec ul{{margin:0 0 6px;padding-left:18px}}
  .vsec li{{margin:2px 0}}
  .cvbody{{margin-top:8px}}
  .cv{{background:#fff;color:#1a1a1a;border-radius:10px;padding:22px 26px;font-size:13px;line-height:1.5}}
  .cv-head h3{{margin:0;font-size:20px;color:#111}}
  .cv-title{{font-weight:600;color:#2b6cff}}
  .cv .cv-sub{{color:#555;font-size:12px;margin-top:2px}}
  .cv-sec{{margin-top:14px}}
  .cv-sec h4{{margin:0 0 4px;font-size:12px;letter-spacing:.06em;text-transform:uppercase;border-bottom:1px solid #e3e3e3;padding-bottom:3px;color:#222}}
  .cv p{{margin:3px 0}}
  .cv ul{{margin:3px 0;padding-left:18px}}
  .cv-item{{margin:6px 0}}
  .cv-align{{color:#2b6cff}}
</style></head><body>
<header><div class="wrap" style="padding:0">
  <h1>Radar de Estágios — Fila de candidatura</h1>
  <div class="hint">Atualizado em {gerado} · <span class="count">{len(pend)} pendente(s)</span> · {len(fila)} no histórico ·
  Em cada vaga: leia a descrição, veja seu currículo ajustado, baixe o .docx, abra a vaga e envie.</div>
</div></header>
<div class="wrap">
  {''.join(cards) if cards else '<p class="muted">Nenhuma vaga ainda. Rode o radar.</p>'}
</div></body></html>'''
    os.makedirs(OUT, exist_ok=True)
    with open(PAINEL_PATH, "w", encoding="utf-8") as f:
        f.write(doc)


if __name__ == "__main__":
    run(dry="--dry" in sys.argv, abrir="--abrir" in sys.argv)
