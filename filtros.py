import re
import unicodedata
from datetime import datetime, timezone

SENIORIDADE_PADRAO = ["senior", "sr.", " sr ", "pleno", " pl ", "especialista", "lead",
                      "principal", "coordenador", "gerente", "diretor", "staff", "iii"]

NIVEL_LABEL = {
    "vacancy_type_internship": "Estágio",
    "vacancy_type_trainee": "Trainee",
    "vacancy_type_effective": "Efetivo/Júnior",
    "vacancy_type_apprentice": "Aprendiz",
    "vacancy_type_temporary": "Temporário",
}


def norm(s):
    if not s:
        return ""
    s = unicodedata.normalize("NFKD", s)
    s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", s.lower()).strip()


def limpar_html(s):
    s = re.sub(r"<\s*(br|/p|/div|/li)\s*/?>", "\n", s or "", flags=re.I)
    s = re.sub(r"<[^>]+>", " ", s)
    s = s.replace("&nbsp;", " ").replace("&amp;", "&").replace("&ccedil;", "ç")
    s = re.sub(r"[ \t]+", " ", s)
    s = re.sub(r"\n\s*\n+", "\n", s)
    return s.strip()


def dias_desde(iso):
    try:
        dt = datetime.fromisoformat(iso.replace("Z", "+00:00"))
        return (datetime.now(timezone.utc) - dt).days
    except Exception:
        return 9999


_RS = re.compile(r"r\$ ?([\d\.]+(?:,\d{2})?)")


def _para_float(t):
    t = t.replace(".", "").replace(",", ".")
    try:
        return float(t)
    except Exception:
        return None


def extrair_bolsa(texto_norm):
    achados = []
    for m in _RS.finditer(texto_norm):
        val = _para_float(m.group(1))
        if val is None:
            continue
        ctx = texto_norm[max(0, m.start() - 40):m.end() + 15]
        eh_bolsa = any(k in ctx for k in ["bolsa", "auxilio estagio", "remuneracao", "salario"])
        eh_diario = any(k in ctx for k in ["dia", "diario", "ao dia", "por dia"])
        achados.append((val, eh_bolsa, eh_diario))
    bolsas = [v for v, b, d in achados if b and not d]
    if bolsas:
        v = max(bolsas)
        return v, f"R$ {v:,.0f}".replace(",", ".")
    cand = [v for v, b, d in achados if not d and 500 <= v <= 8000]
    if cand:
        v = max(cand)
        return v, f"R$ {v:,.0f} (confirmar se e bolsa)".replace(",", ".")
    return None, "bolsa nao informada"


def tem_vr(texto_norm, termos_vr):
    return any(norm(t) in texto_norm for t in termos_vr)


def matches(texto_norm, termos):
    return [t for t in termos if norm(t) in texto_norm]


_CABECALHOS = [
    ("atividades", ["responsabilidades e atribuicoes", "responsabilidades", "atividades", "o que voce vai fazer", "principais atividades"]),
    ("requisitos", ["requisitos e qualificacoes", "requisitos", "qualificacoes", "o que esperamos", "para quem e essa vaga", "pre-requisitos", "o que buscamos"]),
    ("beneficios", ["informacoes adicionais", "beneficios", "o que oferecemos", "o que te oferecemos", "o que voce encontra"]),
]


def secoes_vaga(desc):
    linhas = [l.strip() for l in desc.split("\n") if l.strip()]
    texto = "\n".join(linhas)
    marcadores = []
    for chave, titulos in _CABECALHOS:
        for t in titulos:
            idx = norm(texto).find(norm(t))
            if idx != -1:
                marcadores.append((idx, chave))
                break
    marcadores.sort()
    secoes = {"intro": "", "atividades": "", "requisitos": "", "beneficios": ""}
    if not marcadores:
        secoes["intro"] = texto
        return secoes
    secoes["intro"] = texto[:marcadores[0][0]].strip()
    for i, (ini, chave) in enumerate(marcadores):
        fim = marcadores[i + 1][0] if i + 1 < len(marcadores) else len(texto)
        trecho = texto[ini:fim].strip()
        trecho = re.sub(r"^[^\n]{0,60}\n", "", trecho, count=1)
        secoes[chave] = trecho.strip()
    return secoes


def avaliar(raw, cfg, profile):
    regras = cfg["regras"]
    nome = raw.get("name", "")
    nome_n = norm(nome)
    desc = limpar_html(raw.get("description", ""))
    texto_n = norm(nome + " " + desc)
    wp = raw.get("workplaceType", "")
    estado = raw.get("state", "")
    tipo = raw.get("type", "")
    dias = dias_desde(raw.get("publishedDate", ""))

    niveis = cfg.get("busca", {}).get("niveis") or [cfg.get("busca", {}).get("job_type", "vacancy_type_internship")]
    if tipo not in niveis:
        return None
    if dias > regras.get("max_dias_desde_publicacao", 60):
        return None

    if tipo == "vacancy_type_effective":
        senior = cfg.get("senioridade_excluir", SENIORIDADE_PADRAO)
        if any(norm(t) in f" {nome_n} " for t in senior):
            return None

    if matches(nome_n, cfg.get("termos_excluir_duro", [])):
        return None
    excl = matches(nome_n, cfg.get("termos_excluir", []))
    tech_titulo = matches(nome_n, cfg["termos_tech_obrigatorio"])
    if excl and not tech_titulo:
        return None

    tech_hits = matches(texto_n, cfg["termos_tech_obrigatorio"])
    kw_reais = matches(texto_n, profile["palavras_chave_reais"])
    if not tech_hits or not kw_reais:
        return None

    if wp not in regras["modalidades_aceitas"]:
        return None
    local_ok = (estado in regras["estados_aceitos"]) or (not regras["estados_aceitos"]) or (
        wp == "remote" and regras.get("aceitar_remoto_qualquer_estado", True)
    )
    if not local_ok:
        return None

    bolsa_val, bolsa_rotulo = extrair_bolsa(texto_n)
    bolsa_informada = bolsa_val is not None
    flag_bolsa = ""
    if bolsa_informada:
        if bolsa_val < regras["bolsa_minima"]:
            return None
    else:
        if not regras.get("incluir_bolsa_nao_informada", True):
            return None
        flag_bolsa = "BOLSA NAO INFORMADA"

    vr = tem_vr(texto_n, cfg["termos_vr"])
    flag_vr = ""
    if not vr:
        if regras.get("exigir_vr", True) and not regras.get("incluir_vr_nao_informado", True):
            return None
        flag_vr = "VR NAO IDENTIFICADO"

    sc = cfg["score"]
    score = len(set(kw_reais)) * sc["peso_keyword_match"]
    if wp == "hybrid":
        score += sc["peso_modalidade_hibrido"]
    elif wp == "remote":
        score += sc["peso_modalidade_remoto"]
    if bolsa_informada and bolsa_val >= regras["bolsa_minima"]:
        score += sc["peso_bolsa_ok"]
    if vr:
        score += sc["peso_vr_ok"]
    score += max(0, (regras.get("max_dias_desde_publicacao", 60) - dias)) * sc["peso_recencia_dias"]

    return {
        "id": raw.get("id"),
        "titulo": nome,
        "empresa": raw.get("careerPageName", ""),
        "nivel": NIVEL_LABEL.get(tipo, "Vaga"),
        "cidade": raw.get("city", ""),
        "estado": estado,
        "modalidade": {"hybrid": "Hibrido", "remote": "Remoto", "on-site": "Presencial"}.get(wp, wp),
        "publicada_em": raw.get("publishedDate", "")[:10],
        "dias": dias,
        "prazo": (raw.get("applicationDeadline") or "")[:10],
        "url": raw.get("jobUrl", ""),
        "bolsa_rotulo": bolsa_rotulo,
        "bolsa_valor": bolsa_val,
        "vr": vr,
        "flags": [f for f in [flag_bolsa, flag_vr] if f],
        "keywords_casadas": sorted(set(kw_reais)),
        "score": round(score, 1),
        "descricao": desc,
        "secoes": secoes_vaga(desc),
    }
