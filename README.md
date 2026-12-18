# Salão Rudiene: da agenda de papel à agenda compartilhada

Projeto Integrador do curso de Análise e Desenvolvimento de Sistemas (Centro Universitário Única), na disciplina *Ciência de Dados Aplicada a Dados Públicos e Cidadania Digital*.

**Autor:** Kelvin Araujo Ferreira
**Parceiro externo:** Salão Rudiene, MEI, em Boa Vista/RR

## Sobre o projeto

O salão registra os agendamentos em uma agenda de papel única, sem horário e sem indicação de qual profissional atende. Este projeto transcreveu e analisou a agenda de **dezembro de 2025**, que é o mês de maior movimento, seguindo o framework **CRISP-DM adaptado**. Os principais achados foram:

- foram encontrados **86 registros escritos**: 67 são agendamentos válidos e 19 são nomes riscados, ou seja, **22,1% de rasuras**;
- **56,7%** dos agendamentos válidos se concentraram entre **17 e 24 de dezembro**;
- só **1** agendamento tinha horário anotado.

A devolutiva propõe três melhorias de custo zero: uma agenda compartilhada no Google Agenda, um padrão mínimo de registro e respostas rápidas no WhatsApp Business com cuidados básicos de segurança. Tudo vem acompanhado de um **Guia Cidadão** escrito em linguagem simples.

## Estrutura

```
pi-salao-rudiene/
├── scripts/etl_eda_agenda.py          # ETL + análise exploratória + gráficos
├── dados/agenda_dez2025_tratada.csv   # base tratada e pseudonimizada (sem nomes)
├── dados/DICIONARIO_DE_DADOS.md       # descrição de cada coluna
├── resultados/                        # gráficos (PNG) e resumo_eda.json
└── docs/                              # relatório final e Guia Cidadão (PDF)
```

## Como executar

Requisitos: Python 3.10 ou mais recente, `pandas` e `matplotlib`.

```bash
pip install pandas matplotlib
python3 scripts/etl_eda_agenda.py <transcricao_bruta.csv> resultados/
```

O script executa quatro etapas:

1. **Extração:** lê a transcrição bruta da agenda.
2. **Transformação:** padroniza datas e abreviações, classifica cada registro e **pseudonimiza** os nomes. Cada cliente vira um código `CLI_###`, conforme o art. 13, § 4º, da LGPD.
3. **Carga:** grava a base tratada e, em um arquivo à parte, a tabela de correspondência entre nomes e códigos.
4. **Análise:** gera o `resumo_eda.json` e as figuras.

### Por que a transcrição bruta não está aqui

A transcrição original contém os nomes das clientes, que são dados pessoais. Para cumprir a LGPD, ela **não é versionada**: os arquivos `*_PRIVADO*` estão no `.gitignore` e ficam só com o responsável pelo projeto. A base publicada, `dados/agenda_dez2025_tratada.csv`, já é a versão pseudonimizada, e com ela dá para conferir todos os números do relatório.

### Regras de padronização (confirmadas com a proprietária)

| Na agenda | Significa |
|---|---|
| `C` | serviço de cabelo (geral) |
| `pm`, `PM`, `pé e mão` | unhas (manicure e pedicure) |
| Botox, Blindagem, Realinhamento | química capilar |
| sobrancelha, dep. | estética |
| X grande sem nome | período de "agenda lotada" |

## Licenças

- **Código:** MIT (veja o arquivo `LICENSE`).
- **Base tratada, figuras e documentos:** [Creative Commons CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.pt_BR).
