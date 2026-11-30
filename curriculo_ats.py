import os
import re
import html
import unicodedata

from docx import Document
from docx.shared import Pt, RGBColor


ROTULOS = {
    "linguagens": "Linguagens", "backend_apis": "Backend & APIs",
    "bancos": "Bancos de dados", "ia_generativa": "IA generativa",
    "dados_analise": "Dados & analise", "ferramentas": "Ferramentas",
    "em_desenvolvimento": "Em desenvolvimento",
}


def _norm(s):
    s = unicodedata.normalize("NFKD", s or "")
    s = "".join(c for c in s if not unicodedata.combining(c))
    return s.lower()


def _slug(s):
    s = re.sub(r"[^a-z0-9]+", "-", _norm(s)).strip("-")
    return s[:60] or "vaga"


def _skills_alinhadas(profile, texto_vaga_norm):
    alinhadas = []
    for itens in profile["skills"].values():
        for sk in itens:
            base = re.sub(r"\(.*?\)", "", _norm(sk)).strip()
            chave = base.split()[0] if base else ""
            if chave and (base in texto_vaga_norm or chave in texto_vaga_norm) and sk not in alinhadas:
                alinhadas.append(sk)
    return alinhadas


def _ordenar_itens(itens, texto_vaga_norm):
    return sorted(itens, key=lambda it: sum(1 for t in it.get("tags", []) if _norm(t) in texto_vaga_norm), reverse=True)


def _ordenar_skills(profile, texto_vaga_norm):
    def rel(kv):
        return sum(1 for it in kv[1] if it and _norm(it).split()[0] in texto_vaga_norm)
    return sorted(profile["skills"].items(), key=rel, reverse=True)


def estrutura(profile, vaga):
    texto = _norm(vaga.get("titulo", "") + " " + vaga.get("descricao", ""))
    return {
        "alinhadas": _skills_alinhadas(profile, texto),
        "skills": [(ROTULOS.get(c, c), itens) for c, itens in _ordenar_skills(profile, texto) if itens],
        "experiencias": _ordenar_itens(profile["experiencias"], texto),
        "projetos": _ordenar_itens(profile.get("projetos", []), texto),
    }


def _h(doc, texto):
    p = doc.add_paragraph()
    r = p.add_run(texto.upper())
    r.bold = True
    r.font.size = Pt(11)
    r.font.color.rgb = RGBColor(0x1A, 0x1A, 0x1A)
    p.paragraph_format.space_before = Pt(10)
    p.paragraph_format.space_after = Pt(2)


def _linha(doc, texto, bold=False, size=10, italic=False):
    p = doc.add_paragraph()
    r = p.add_run(texto)
    r.bold, r.italic = bold, italic
    r.font.size = Pt(size)
    p.paragraph_format.space_after = Pt(1)


def _bullet(doc, texto):
    p = doc.add_paragraph(style="List Bullet")
    p.add_run(texto).font.size = Pt(10)
    p.paragraph_format.space_after = Pt(1)


def gerar_docx(profile, vaga, pasta_saida):
    est = estrutura(profile, vaga)
    doc = Document()
    for s in doc.sections:
        s.top_margin = s.bottom_margin = Pt(36)
        s.left_margin = s.right_margin = Pt(44)
    normal = doc.styles["Normal"]
    normal.font.name = "Calibri"
    normal.font.size = Pt(10)

    p = doc.add_paragraph()
    r = p.add_run(profile["nome"])
    r.bold = True
    r.font.size = Pt(18)
    p.paragraph_format.space_after = Pt(0)
    _linha(doc, profile["titulo"], bold=True, size=11)
    contato = " | ".join(x for x in [profile.get("local"), profile.get("telefone"),
                                     profile.get("email"), profile.get("github"),
                                     profile.get("linkedin")] if x)
    _linha(doc, contato, size=9)

    _h(doc, "Resumo profissional")
    _linha(doc, profile["resumo_base"], size=10)
    if est["alinhadas"]:
        _linha(doc, "Alinhado com esta vaga: " + ", ".join(est["alinhadas"][:12]) + ".", size=10, italic=True)

    _h(doc, "Competencias tecnicas")
    for rotulo, itens in est["skills"]:
        _linha(doc, f"{rotulo}: " + ", ".join(itens), size=10)

    _h(doc, "Experiencia profissional")
    for exp in est["experiencias"]:
        cab = exp["cargo"] + (f" — {exp['empresa']}" if exp.get("empresa") else "")
        _linha(doc, cab, bold=True, size=10)
        extra = " | ".join(x for x in [exp.get("local"), exp.get("periodo")] if x)
        if extra:
            _linha(doc, extra, size=9, italic=True)
        for b in exp["bullets"]:
            _bullet(doc, b)

    if est["projetos"]:
        _h(doc, "Projetos em destaque")
        for pr in est["projetos"]:
            _linha(doc, f"{pr['nome']}  ({pr['stack']})", bold=True, size=10)
            _bullet(doc, pr["descricao"])

    _h(doc, "Formacao academica")
    for f in profile["formacao"]:
        _linha(doc, f"{f['curso']} — {f['instituicao']} ({f['status']})", size=10)

    if profile.get("certificacoes"):
        _h(doc, "Certificacoes")
        for c in profile["certificacoes"]:
            _bullet(doc, c)

    os.makedirs(pasta_saida, exist_ok=True)
    nome_arq = f"CV_{_slug(profile['nome'])}_{_slug(vaga.get('empresa', ''))}_{vaga.get('id', '')}.docx"
    caminho = os.path.join(pasta_saida, nome_arq)
    doc.save(caminho)
    return caminho, est["alinhadas"]


def html_curriculo(profile, vaga):
    est = estrutura(profile, vaga)
    e = html.escape

    def sec(titulo, corpo):
        return f'<div class="cv-sec"><h4>{e(titulo)}</h4>{corpo}</div>'

    contato = " · ".join(e(x) for x in [profile.get("local"), profile.get("telefone"),
                                        profile.get("email"), profile.get("github"),
                                        profile.get("linkedin")] if x)
    resumo = f"<p>{e(profile['resumo_base'])}</p>"
    if est["alinhadas"]:
        resumo += f'<p class="cv-align"><b>Alinhado com esta vaga:</b> {e(", ".join(est["alinhadas"][:12]))}.</p>'

    skills = "".join(f'<p><b>{e(r)}:</b> {e(", ".join(it))}</p>' for r, it in est["skills"])

    exps = ""
    for exp in est["experiencias"]:
        cab = e(exp["cargo"]) + (f" — {e(exp['empresa'])}" if exp.get("empresa") else "")
        extra = " | ".join(e(x) for x in [exp.get("local"), exp.get("periodo")] if x)
        bl = "".join(f"<li>{e(b)}</li>" for b in exp["bullets"])
        exps += f'<div class="cv-item"><b>{cab}</b>{f"<div class=cv-sub>{extra}</div>" if extra else ""}<ul>{bl}</ul></div>'

    projs = ""
    for pr in est["projetos"]:
        projs += f'<div class="cv-item"><b>{e(pr["nome"])}</b> <span class="cv-sub">({e(pr["stack"])})</span><ul><li>{e(pr["descricao"])}</li></ul></div>'

    form = "".join(f"<p>{e(f['curso'])} — {e(f['instituicao'])} ({e(f['status'])})</p>" for f in profile["formacao"])
    certs = ""
    if profile.get("certificacoes"):
        certs = sec("Certificações", "<ul>" + "".join(f"<li>{e(c)}</li>" for c in profile["certificacoes"]) + "</ul>")

    return f'''<div class="cv">
      <div class="cv-head"><h3>{e(profile['nome'])}</h3><div class="cv-title">{e(profile['titulo'])}</div><div class="cv-sub">{contato}</div></div>
      {sec("Resumo profissional", resumo)}
      {sec("Competências técnicas", skills)}
      {sec("Experiência profissional", exps)}
      {sec("Projetos em destaque", projs) if projs else ""}
      {sec("Formação acadêmica", form)}
      {certs}
    </div>'''
