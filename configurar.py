import json
import os

BASE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(BASE, "data")
CFG = os.path.join(DATA, "config.json")
CFG_EX = os.path.join(DATA, "config.example.json")


def _strip_docs(obj):
    if isinstance(obj, dict):
        return {k: _strip_docs(v) for k, v in obj.items() if not k.startswith("_")}
    if isinstance(obj, list):
        return [_strip_docs(v) for v in obj]
    return obj


def carregar():
    path = CFG if os.path.exists(CFG) else CFG_EX
    with open(path, "r", encoding="utf-8") as f:
        return _strip_docs(json.load(f))


def pergunta(texto, atual):
    r = input(f"{texto}\n  [atual: {atual}]\n  > ").strip()
    return r


def perg_num(texto, atual):
    r = pergunta(texto, atual)
    if not r:
        return atual
    try:
        return int(r.replace("R$", "").replace(".", "").strip())
    except ValueError:
        print("  (valor invalido, mantido)")
        return atual


def perg_bool(texto, atual):
    r = pergunta(texto + " (s/n)", "sim" if atual else "nao").strip().lower()
    if not r:
        return atual
    return r.startswith("s")


def perg_lista(texto, atual, exemplo=""):
    ex = f" (ex.: {exemplo})" if exemplo else ""
    r = pergunta(texto + " — separe por virgula" + ex, ", ".join(map(str, atual)))
    if not r:
        return atual
    return [x.strip() for x in r.split(",") if x.strip()]


def perg_opcoes(texto, atual, opcoes):
    linhas = "  ".join(f"[{k}]={v}" for k, v in opcoes.items())
    r = pergunta(f"{texto}\n  opcoes: {linhas}", atual)
    if not r:
        return atual
    return opcoes.get(r.strip(), atual)


def main():
    print("=" * 60)
    print("  CONFIGURADOR DO RADAR DE ESTAGIOS")
    print("  Enter = manter o valor atual.")
    print("=" * 60)
    c = carregar()
    r = c["regras"]
    b = c["busca"]
    s = c["score"]

    print("\n--- O QUE BUSCAR ---")
    b["termos"] = perg_lista(
        "Palavras-chave da sua area", b["termos"],
        "python, backend, dados / enfermagem, ux, marketing",
    )
    tipos = {
        "1": "vacancy_type_internship", "2": "vacancy_type_trainee",
        "3": "vacancy_type_effective", "4": "vacancy_type_apprentice",
    }
    atual_niveis = b.get("niveis") or ([b["job_type"]] if b.get("job_type") else ["vacancy_type_internship"])
    atual_num = ",".join(k for k, v in tipos.items() if v in atual_niveis) or "1"
    print("\nNiveis (pode marcar varios): [1] Estagio  [2] Trainee  [3] Efetivo/Junior  [4] Aprendiz")
    r = pergunta("Quais niveis buscar? separe por virgula (ex.: 1,2,3)", atual_num)
    escolhidos = [tipos[k.strip()] for k in r.split(",") if k.strip() in tipos]
    b["niveis"] = escolhidos or atual_niveis
    b.pop("job_type", None)
    if "vacancy_type_effective" in b["niveis"]:
        print("  (Efetivo marcado: vou filtrar para trazer so vagas junior/entrada.)")

    print("\n--- ONDE E COMO ---")
    r["estados_aceitos"] = perg_lista(
        "Estados aceitos (nome completo; vazio = qualquer)", r["estados_aceitos"],
        "São Paulo, Rio de Janeiro",
    )
    mods = perg_lista(
        "Modalidades (hybrid, remote, on-site)", r["modalidades_aceitas"],
        "hybrid, remote",
    )
    r["modalidades_aceitas"] = [m for m in mods if m in ("hybrid", "remote", "on-site")] or r["modalidades_aceitas"]
    r["aceitar_remoto_qualquer_estado"] = perg_bool(
        "Aceitar vaga REMOTA de qualquer estado?", r["aceitar_remoto_qualquer_estado"],
    )

    print("\n--- REMUNERACAO ---")
    r["bolsa_minima"] = perg_num("Bolsa/salario minimo em R$", r["bolsa_minima"])
    r["incluir_bolsa_nao_informada"] = perg_bool(
        "Incluir vagas que NAO informam o valor (marcadas)?", r["incluir_bolsa_nao_informada"],
    )
    r["exigir_vr"] = perg_bool("Valorizar vale-refeicao/alimentacao?", r["exigir_vr"])

    print("\n--- FILTRO FINO ---")
    r["max_dias_desde_publicacao"] = perg_num(
        "Idade maxima da vaga (dias)", r["max_dias_desde_publicacao"],
    )
    s["score_minimo_para_notificar"] = perg_num(
        "Pontuacao minima p/ notificar (menor = mais vagas)", s["score_minimo_para_notificar"],
    )
    c["termos_excluir"] = perg_lista(
        "Areas a EVITAR no titulo (vazio = nenhuma)", c.get("termos_excluir", []),
        "rh, juridico, vendas",
    )

    os.makedirs(DATA, exist_ok=True)
    with open(CFG, "w", encoding="utf-8") as f:
        json.dump(c, f, ensure_ascii=False, indent=2)
    print("\n" + "=" * 60)
    print(f"  Salvo em data/config.json")
    print("  Rode agora:  python radar.py")
    print("=" * 60)


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("\nCancelado. Nada foi alterado.")
