# Radar de Estágios — Tecnologia

Robô que roda no seu Windows, busca **vagas de estágio em tecnologia no Gupy**,
filtra pelas suas regras, gera um **currículo ATS ajustado por vaga** (só com o que
você realmente sabe) e **notifica no PC** quando aparece vaga nova. Você revisa e
envia — a candidatura final é sua.

## O que ele faz (e o que NÃO faz)

**Faz, sozinho e 24/7:**
- Busca estágios tech no Gupy (API pública, sem login).
- Aplica as regras: estágio, **São Paulo ou remoto**, **híbrido/remoto**, **bolsa ≥ R$1.800**,
  **VR**, relevância com o seu perfil, e as **mais recentes** primeiro.
- Bolsa/VR não informados: **inclui e marca** (quase nenhuma vaga Gupy publica o valor).
- Gera um `.docx` ATS por vaga, reordenando competências/experiências para destacar
  o que casa com a vaga — **nunca inventa** skills (fonte: `data/profile.json`).
- Mostra tudo no painel `out/painel.html` e dispara uma **notificação do Windows**.

**NÃO faz (de propósito):**
- **Não envia a candidatura sozinho.** O envio final (anexar currículo, responder
  perguntas da vaga, confirmar) é seu — é o que mantém sua conta segura e dentro das
  regras dos portais.
- **Não mexe no LinkedIn.** Automação de candidatura lá viola os termos e arrisca
  banir sua conta. Use o radar para achar/ajustar e candidate-se manualmente.

## Começando (qualquer pessoa pode usar)

Serve para **qualquer área**, não só tecnologia — é só trocar as palavras de busca
e as regras.

### Jeito mais fácil: menu interativo
Dê **duplo clique** no atalho `Radar de Estagios.bat` (ou rode `menu.ps1`). Ele:
1. Na **primeira vez**, abre o **seletor de arquivos** para você escolher seu
   currículo em **PDF/DOCX/TXT**, lê o texto e monta seu perfil (`data/profile.json`);
2. pergunta se quer ajustar as **regras** de busca;
3. pergunta se quer **rodar a varredura agora** — e, ao terminar, **abre o painel**
   com as vagas, cada uma com descrição completa, requisitos, benefícios e o seu
   currículo já ajustado para ela.

### Pelo terminal
Depois de clonar/baixar:

```powershell
# 1) Instale a dependência do currículo
pip install python-docx

# 2) Defina suas regras respondendo perguntas (bolsa, modalidade, estados, área, tipo de vaga...)
python configurar.py

# 3) Preencha seu currículo (abra data/profile.json e substitua pelos SEUS dados)
#    — o gerador só usa o que estiver aí, nunca inventa skill.

# 4) Rode
python radar.py
```

No primeiro `python radar.py`, se não existir `data/config.json` ou `data/profile.json`,
eles são criados automaticamente a partir dos modelos `*.example.json`.

> Buscando **efetivo/CLT, trainee ou aprendiz** em vez de estágio? É só escolher no
> `configurar.py` (ou mudar `busca.job_type` no `config.json`).

## Como usar

### 1. Teste manual
```powershell
python radar.py --dry   # busca de verdade, gera CVs e painel, mas NÃO notifica nem marca vistas
python radar.py         # execução real: marca vagas como vistas e notifica as novas
```
Abra `out/painel.html` para ver a fila. Cada card tem **"Abrir vaga & candidatar"**
e o **currículo .docx** para baixar e anexar.

### 2. Ligar o 24/7 (Agendador de Tarefas)
```powershell
powershell -ExecutionPolicy Bypass -File .\instalar_agendador.ps1
```
Passa a rodar ao logar e a cada 3 horas. Testar na hora:
```powershell
Start-ScheduledTask -TaskName RadarEstagios
```

## Ajustes (sem mexer no código)

- **Assistente** → `python configurar.py` (jeito mais fácil: responde perguntas e grava tudo).
- **Suas regras** → `data/config.json`
  - `bolsa_minima`, `exigir_vr`, `modalidades_aceitas`, `estados_aceitos`,
    `busca.job_type` (estágio/efetivo/trainee/aprendiz), termos de busca,
    `termos_excluir`, pesos do score, `score_minimo_para_notificar`.
  - Modelo documentado em `data/config.example.json`.
- **Seu currículo / skills reais** → `data/profile.json`
  - É a **fonte da verdade**. O gerador ATS só usa o que está aqui. Adicione/edite
    skills, bullets, projetos conforme evoluir — inclusive sua URL do LinkedIn.
  - Modelo em `data/profile.example.json`.

Seus dados pessoais (`profile.json`, `config.json`, `seen.json`, `fila.json`) ficam
fora do Git pelo `.gitignore` — quem clonar o repo começa pelos modelos.

## Arquivos

| Arquivo | Função |
|---|---|
| `radar.py` | Orquestrador: busca → filtra → gera CV → painel → notifica |
| `gupy_source.py` | Busca na API pública do Portal Gupy |
| `filtros.py` | Regras (bolsa, VR, modalidade, local, tech, recência) e score |
| `curriculo_ats.py` | Gera o `.docx` ATS por vaga a partir do `profile.json` |
| `notificar.py` | Notificação (toast) do Windows |
| `run.ps1` | Executa uma rodada (chamado pelo agendador), com log |
| `instalar_agendador.ps1` | Registra a tarefa 24/7 |
| `data/profile.json` | Seu perfil — fonte da verdade do currículo |
| `data/config.json` | Suas regras |
| `data/seen.json` | Vagas já vistas (evita notificar repetido) |
| `data/fila.json` | Histórico/fila de candidatura |
| `out/painel.html` | Painel de revisão |
| `out/curriculos/` | Currículos `.docx` gerados |

## Limitações honestas
- A **bolsa** é extraída do texto da vaga; quando não há valor, a vaga entra marcada
  como "bolsa não informada" — confira no anúncio antes de aplicar.
- A relevância é por palavras-chave; pode escapar uma vaga fora do alvo. Ajuste
  `termos_excluir` / `score_minimo_para_notificar` no config para calibrar.
- Fonte atual: **Gupy**. LinkedIn e programas de estágio são busca/candidatura manual.
