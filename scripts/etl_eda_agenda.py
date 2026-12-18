"""
ETL + EDA da agenda física do Salão Rudiene (Boa Vista/RR) — dezembro/2025.
Projeto Integrador: Ciência de Dados Aplicada a Dados Públicos e Cidadania Digital.
Autor: Kelvin Araujo Ferreira.

Uso:
    python3 etl_eda_agenda.py <csv_bruto> <pasta_saida>

Etapas:
  1. EXTRAÇÃO  - lê a transcrição manual das páginas fotografadas (CSV bruto, com nomes).
  2. TRANSFORMAÇÃO
       - padroniza datas e dia da semana;
       - padroniza abreviações de procedimento (pm, PM, "pé e mão", C, Botox...);
       - classifica cada registro em categoria de serviço;
       - PSEUDONIMIZA os nomes (LGPD, art. 13, § 4º): cada cliente vira CLI_###.
  3. CARGA      - grava a base tratada (sem nomes) e, à parte, a tabela de
                  correspondência (privada, nunca versionada).
  4. EDA        - estatísticas descritivas (resumo_eda.json) e gráficos (PNG).
"""
import sys
import json
import unicodedata
from pathlib import Path

import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

BRUTO = Path(sys.argv[1])
SAIDA = Path(sys.argv[2])
SAIDA.mkdir(parents=True, exist_ok=True)

DIAS_PT = ["segunda", "terça", "quarta", "quinta", "sexta", "sábado", "domingo"]

# ---------------------------------------------------------------- 1. EXTRAÇÃO
bruto = pd.read_csv(BRUTO, dtype=str).fillna("")

# ----------------------------------------------------------- 2. TRANSFORMAÇÃO
df = bruto.copy()
df["data"] = pd.to_datetime(df["data"], format="%Y-%m-%d")
df["dia_semana"] = df["data"].dt.dayofweek.map(lambda i: DIAS_PT[i])
df["ordem_no_dia"] = pd.to_numeric(df["ordem"], errors="coerce").astype("Int64")


def sem_acento(txt: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", txt)
                   if unicodedata.category(c) != "Mn")


# Regras de padronização (confirmadas com a proprietária):
#   "C" = serviço de cabelo em geral; "pm"/"PM"/"pé e mão" = unhas;
#   botox, blindagem, realinhamento = química capilar; sobrancelha/depilação = estética.
def servicos(proc: str) -> list:
    p = sem_acento(proc.lower()).replace(".", " ").replace(",", " ")
    tokens = p.replace("/", " ").split()
    out = []
    if "pm" in tokens or "pe e mao" in p or "pe" in tokens:
        out.append("unhas")
    if "c" in tokens or "cabelo" in tokens:
        out.append("cabelo")
    if any(t in p for t in ("botox", "blindagem", "realinhamento")):
        out.append("quimica_capilar")
    if "sobrancelha" in p or "dep" in tokens:
        out.append("estetica")
    return out


df["servicos"] = df["procedimento_bruto"].map(servicos)
df["n_servicos"] = df["servicos"].map(len)


def categoria(s: list) -> str:
    if not s:
        return "nao_informado"
    return s[0] if len(s) == 1 else "combinado"


df["categoria"] = df["servicos"].map(categoria)
df.loc[~df["situacao"].isin(["ativo", "rasura"]), "categoria"] = ""


# Pseudonimização: normaliza o nome (sem acento, sem "D.", minúsculo) e
# atribui um código sequencial na ordem da primeira aparição.
def chave_nome(nome: str) -> str:
    n = sem_acento(nome.lower()).replace("d. ", "").strip()
    return "" if (not n or n.startswith("[ilegivel")) else n


df["_chave"] = df["cliente_bruto"].map(chave_nome)
codigos, mapa = {}, []
for chave, original in zip(df["_chave"], df["cliente_bruto"]):
    if chave and chave not in codigos:
        codigos[chave] = f"CLI_{len(codigos) + 1:03d}"
        mapa.append({"cliente_id": codigos[chave], "nome_original": original})
df["cliente_id"] = df["_chave"].map(lambda k: codigos.get(k, ""))
df.loc[(df["cliente_id"] == "") & df["situacao"].isin(["ativo", "rasura"]),
       "cliente_id"] = "NAO_IDENTIFICADO"


# Observações também podem citar nomes: substitui por código antes de gravar.
def obs_sem_nome(txt: str) -> str:
    for orig in bruto["cliente_bruto"].unique():
        k = chave_nome(orig)
        if k and orig and orig in txt:
            txt = txt.replace(orig, codigos[k])
    return txt


df["observacao"] = df["observacao"].map(obs_sem_nome)

# ------------------------------------------------------------------ 3. CARGA
tratada = df[["data", "dia_semana", "ordem_no_dia", "cliente_id", "categoria",
              "n_servicos", "situacao", "marcador", "observacao"]].copy()
tratada["data"] = tratada["data"].dt.strftime("%Y-%m-%d")
tratada.to_csv(SAIDA / "agenda_dez2025_tratada.csv", index=False)
pd.DataFrame(mapa).to_csv(SAIDA / "PRIVADO_correspondencia_clientes.csv", index=False)

# -------------------------------------------------------------------- 4. EDA
ativos = df[df["situacao"] == "ativo"]
rasuras = df[df["situacao"] == "rasura"]
bloqueios = df[df["situacao"] == "bloqueio_lotado"]

todos_dias = pd.date_range("2025-12-01", "2025-12-31")
por_dia = ativos.groupby("data").size().reindex(todos_dias, fill_value=0)
ras_dia = rasuras.groupby("data").size().reindex(todos_dias, fill_value=0)

dias_com_registro = int((por_dia > 0).sum())
semana_natal = int(ativos[ativos["data"].dt.day.between(17, 24)].shape[0])
freq_cli = ativos[ativos["cliente_id"] != "NAO_IDENTIFICADO"]["cliente_id"].value_counts()

resumo = {
    "registros_ativos": int(len(ativos)),
    "rasuras": int(len(rasuras)),
    "total_escrito": int(len(ativos) + len(rasuras)),
    "taxa_rasura_pct": round(100 * len(rasuras) / (len(ativos) + len(rasuras)), 1),
    "dias_com_registro": dias_com_registro,
    "media_por_dia_com_registro": round(len(ativos) / dias_com_registro, 2),
    "atend_1a_quinzena": int((ativos["data"].dt.day <= 15).sum()),
    "atend_2a_quinzena": int((ativos["data"].dt.day > 15).sum()),
    "atend_17_a_24": semana_natal,
    "pct_17_a_24": round(100 * semana_natal / len(ativos), 1),
    "rasuras_17_a_24": int(rasuras["data"].dt.day.between(17, 24).sum()),
    "dia_pico": por_dia.idxmax().strftime("%d/%m"),
    "pico_ativos": int(por_dia.max()),
    "dias_com_bloqueio_lotado": sorted(bloqueios["data"].dt.strftime("%d/%m").unique()),
    "n_periodos_bloqueio": int(len(bloqueios)),
    "clientes_unicas": int(freq_cli.size),
    "clientes_recorrentes": int((freq_cli >= 2).sum()),
    "max_visitas_uma_cliente": int(freq_cli.max()),
    "sem_procedimento": int((ativos["categoria"] == "nao_informado").sum()),
    "pct_sem_procedimento": round(100 * (ativos["categoria"] == "nao_informado").mean(), 1),
    "registros_com_horario": int(bruto["observacao"].str.contains("horário explícito").sum()),
    "por_categoria": ativos["categoria"].value_counts().to_dict(),
    "por_dia_semana": ativos["dia_semana"].value_counts().reindex(DIAS_PT, fill_value=0).to_dict(),
    "por_dia": {d.strftime("%d/%m"): int(v) for d, v in por_dia.items()},
    "rasuras_por_dia": {d.strftime("%d/%m"): int(v) for d, v in ras_dia.items() if v},
    "marcadores_sem_significado": int((df["marcador"] != "").sum()),
}
(SAIDA / "resumo_eda.json").write_text(json.dumps(resumo, ensure_ascii=False, indent=2))

# ---------------------------------------------------------------- Gráficos
AZUL, LARANJA = "#2a78d6", "#eb6834"
TXT, TXT2, GRADE = "#0b0b0b", "#52514e", "#e4e3df"
plt.rcParams.update({"font.family": "Liberation Sans", "font.size": 9,
                     "axes.edgecolor": GRADE, "axes.labelcolor": TXT2,
                     "xtick.color": TXT2, "ytick.color": TXT2})

# Figura 1 – agendamentos e rasuras por dia
fig, ax = plt.subplots(figsize=(7.2, 3.2), dpi=200)
x = range(1, 32)
ax.bar(x, por_dia.values, width=0.7, color=AZUL, label="Agendamentos válidos")
ax.bar(x, ras_dia.values, width=0.7, bottom=por_dia.values + 0.08,
       color=LARANJA, label="Rasuras (nomes riscados)")
for d in bloqueios["data"].dt.day.unique():
    ax.text(d, por_dia.iloc[d - 1] + ras_dia.iloc[d - 1] + 0.3, "X",
            ha="center", va="bottom", fontsize=7, color=TXT2)
ax.text(25, 0.9, "Natal\n(fechado)", ha="center", fontsize=6.5, color=TXT2)
ax.set_xticks(list(x))
ax.set_xticklabels([str(i) for i in x], fontsize=7)
ax.set_xlabel("Dia de dezembro de 2025")
ax.set_ylabel("Registros na agenda")
ax.yaxis.grid(True, color=GRADE, linewidth=0.6)
ax.set_axisbelow(True)
for s in ("top", "right"):
    ax.spines[s].set_visible(False)
ax.legend(frameon=False, fontsize=8, loc="upper left")
ax.text(31.4, ax.get_ylim()[1] * 0.98, "X = período riscado como\n\"agenda lotada\"",
        ha="right", va="top", fontsize=6.5, color=TXT2)
fig.tight_layout()
fig.savefig(SAIDA / "fig1_registros_por_dia.png")
plt.close(fig)

# Figura 2 – categorias de serviço
rotulos = {"unhas": "Unhas (pé e mão)", "cabelo": "Cabelo (\"C\")",
           "quimica_capilar": "Química capilar (botox, blindagem...)",
           "nao_informado": "Procedimento não anotado", "combinado": "Combinado (2+ serviços)",
           "estetica": "Estética"}
cat = ativos["categoria"].value_counts().sort_values()
fig, ax = plt.subplots(figsize=(6.4, 2.6), dpi=200)
ax.barh([rotulos[c] for c in cat.index], cat.values, height=0.6, color=AZUL)
for i, v in enumerate(cat.values):
    ax.text(v + 0.3, i, f"{v} ({100 * v / cat.sum():.0f}%)", va="center", fontsize=8, color=TXT)
ax.set_xlabel("Agendamentos válidos")
ax.xaxis.grid(True, color=GRADE, linewidth=0.6)
ax.set_axisbelow(True)
for s in ("top", "right"):
    ax.spines[s].set_visible(False)
ax.set_xlim(0, cat.max() * 1.25)
fig.tight_layout()
fig.savefig(SAIDA / "fig2_categorias.png")
plt.close(fig)

# Figura 3 – agendamentos por dia da semana
dsem = ativos["dia_semana"].value_counts().reindex(DIAS_PT, fill_value=0)
fig, ax = plt.subplots(figsize=(6.4, 2.6), dpi=200)
ax.bar(range(7), dsem.values, width=0.6, color=AZUL)
for i, v in enumerate(dsem.values):
    ax.text(i, v + 0.3, str(v), ha="center", fontsize=8, color=TXT)
ax.set_xticks(range(7))
ax.set_xticklabels([d.capitalize() for d in DIAS_PT])
ax.set_ylabel("Agendamentos válidos")
ax.yaxis.grid(True, color=GRADE, linewidth=0.6)
ax.set_axisbelow(True)
for s in ("top", "right"):
    ax.spines[s].set_visible(False)
fig.tight_layout()
fig.savefig(SAIDA / "fig3_dia_semana.png")
plt.close(fig)

print(json.dumps({k: v for k, v in resumo.items() if k != "por_dia"},
                 ensure_ascii=False, indent=2))
