import json
import os
import re

BASE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(BASE, "data")
PROF = os.path.join(DATA, "profile.json")
PROF_EX = os.path.join(DATA, "profile.example.json")

CATS = [
    ("linguagens", "Linguagens de programacao"),
    ("backend_apis", "Backend / APIs / frameworks"),
    ("bancos", "Bancos de dados"),
    ("ia_generativa", "IA / dados avancados (opcional)"),
    ("dados_analise", "Dados & analise (ex.: Excel, Power BI, Pandas)"),
    ("ferramentas", "Ferramentas (ex.: Git, Figma, etc.)"),
    ("em_desenvolvimento", "Estou aprendendo (opcional)"),
]


def carregar_base():
    path = PROF if os.path.exists(PROF) else PROF_EX
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def ask(label, atual=""):
    suf = f" [{atual}]" if atual else ""
    r = input(f"{label}{suf}: ").strip()
    return r or atual


def ask_lista(label, atual=None):
    atual = atual or []
    base = ", ".join(atual) if atual else ""
    r = input(f"{label} (separe por virgula){f' [{base}]' if base else ''}: ").strip()
    if not r:
        return atual
    return [x.strip() for x in r.split(",") if x.strip()]


def ask_bullets(label):
    print(f"{label} (uma por linha; linha vazia para terminar):")
    out = []
    while True:
        l = input("  - ").strip()
        if not l:
            break
        out.append(l)
    return out


def selecionar_arquivo():
    try:
        import tkinter as tk
        from tkinter import filedialog
        root = tk.Tk()
        root.withdraw()
        root.attributes("-topmost", True)
        caminho = filedialog.askopenfilename(
            title="Selecione seu curriculo (PDF, DOCX ou TXT)",
            filetypes=[("Curriculo", "*.pdf *.docx *.txt *.md"), ("Todos", "*.*")],
        )
        root.destroy()
        return caminho or ""
    except Exception:
        return input("Cole o caminho do seu curriculo (ou Enter para pular): ").strip().strip('"')


def extrair_texto(caminho):
    ext = os.path.splitext(caminho)[1].lower()
    try:
        if ext in (".txt", ".md"):
            return open(caminho, encoding="utf-8", errors="ignore").read()
        if ext == ".docx":
            from docx import Document
            return "\n".join(p.text for p in Document(caminho).paragraphs)
        if ext == ".pdf":
            try:
                from pypdf import PdfReader
            except ImportError:
                from PyPDF2 import PdfReader
            return "\n".join((pg.extract_text() or "") for pg in PdfReader(caminho).pages)
    except Exception as e:
        print(f"  (nao consegui ler o arquivo: {e})")
    return ""


def derivar_keywords(prof):
    kws = set(prof.get("palavras_chave_reais", []))
    for itens in prof["skills"].values():
        for it in itens:
            for w in re.split(r"[^a-z0-9+#]+", it.lower()):
                if len(w) >= 2:
                    kws.add(w)
    return sorted(kws)


def auto_tags(texto, keywords):
    t = texto.lower()
    return [k for k in keywords if k in t][:12]


def main():
    print("=" * 60)
    print("  MONTAR MEU CURRICULO")
    print("  O robo so usa estes dados — nunca inventa nada.")
    print("  Enter em branco mantem o que ja existe.")
    print("=" * 60)
    prof = carregar_base()

    resp = input("\nTem um curriculo em PDF/DOCX/TXT? Vou abrir o seletor de arquivos. (S/n): ").strip()
    if not resp.lower().startswith("n"):
        print("  Abrindo o seletor de arquivos... (procure a janela do Windows)")
        cam = selecionar_arquivo()
        if cam and os.path.exists(cam):
            txt = extrair_texto(cam)
            if txt.strip():
                print(f"\n  Curriculo lido: {os.path.basename(cam)}")
                print("----- TEXTO DO SEU CURRICULO (copie daqui para responder abaixo) -----")
                print(txt.strip()[:3000])
                print("----- fim -----\n")
            else:
                print("  (nao consegui extrair texto; segue o preenchimento manual)")
        else:
            print("  (nenhum arquivo selecionado; segue o preenchimento manual)")

    print("--- DADOS BASICOS ---")
    prof["nome"] = ask("Nome completo", prof.get("nome", ""))
    prof["titulo"] = ask("Titulo (ex.: Estudante de Eng. de Software / Dev Backend)", prof.get("titulo", ""))
    prof["local"] = ask("Cidade, UF", prof.get("local", ""))
    prof["telefone"] = ask("Telefone", prof.get("telefone", ""))
    prof["email"] = ask("E-mail", prof.get("email", ""))
    prof["github"] = ask("GitHub (opcional)", prof.get("github", ""))
    prof["linkedin"] = ask("LinkedIn (opcional)", prof.get("linkedin", ""))

    print("\n--- RESUMO ---")
    prof["resumo_base"] = ask("Resumo (2-3 frases sobre voce)", prof.get("resumo_base", ""))

    print("\n--- COMPETENCIAS ---")
    for chave, label in CATS:
        prof["skills"][chave] = ask_lista(label, prof["skills"].get(chave, []))

    prof["palavras_chave_reais"] = derivar_keywords(prof)
    keywords = prof["palavras_chave_reais"]

    print("\n--- EXPERIENCIAS ---")
    if input("Cadastrar experiencias agora? (s/n): ").strip().lower().startswith("s"):
        exps = []
        while True:
            cargo = input("\nCargo (Enter para encerrar): ").strip()
            if not cargo:
                break
            empresa = input("Empresa: ").strip()
            local = input("Local (opcional): ").strip()
            periodo = input("Periodo (ex.: 2024 - atual): ").strip()
            bullets = ask_bullets("Atividades/entregas")
            exps.append({"cargo": cargo, "empresa": empresa, "local": local,
                         "periodo": periodo, "bullets": bullets,
                         "tags": auto_tags(" ".join(bullets) + " " + cargo, keywords)})
        if exps:
            prof["experiencias"] = exps

    print("\n--- PROJETOS (opcional) ---")
    if input("Cadastrar projetos agora? (s/n): ").strip().lower().startswith("s"):
        projs = []
        while True:
            nome = input("\nNome do projeto (Enter para encerrar): ").strip()
            if not nome:
                break
            stack = input("Stack (ex.: Python, React): ").strip()
            desc = input("Descricao: ").strip()
            projs.append({"nome": nome, "stack": stack, "descricao": desc,
                          "tags": auto_tags(stack + " " + desc, keywords)})
        if projs:
            prof["projetos"] = projs

    print("\n--- FORMACAO ---")
    curso = ask("Curso", prof["formacao"][0].get("curso", "") if prof.get("formacao") else "")
    inst = ask("Instituicao", prof["formacao"][0].get("instituicao", "") if prof.get("formacao") else "")
    status = ask("Status (ex.: 4o semestre - em curso)", prof["formacao"][0].get("status", "") if prof.get("formacao") else "")
    prof["formacao"] = [{"curso": curso, "instituicao": inst, "status": status}]

    prof["certificacoes"] = ask_lista("\nCertificacoes", prof.get("certificacoes", []))

    os.makedirs(DATA, exist_ok=True)
    with open(PROF, "w", encoding="utf-8") as f:
        json.dump(prof, f, ensure_ascii=False, indent=2)
    print("\n" + "=" * 60)
    print("  Curriculo salvo em data/profile.json")
    print("  Agora rode o radar — os curriculos saem ajustados por vaga.")
    print("=" * 60)


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("\nCancelado. Nada foi alterado.")
