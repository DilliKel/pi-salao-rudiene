# Dicionário de dados: `agenda_dez2025_tratada.csv`

**Fonte:** agenda física do Salão Rudiene, de 01 a 31/12/2025. As 14 páginas foram fotografadas e transcritas manualmente em novembro de 2026.

| Variável | Descrição | Tipo | Observação |
|---|---|---|---|
| `data` | Data do agendamento | data (AAAA-MM-DD) | Vem do cabeçalho da página |
| `dia_semana` | Dia da semana, em português | texto | Calculado a partir de `data` |
| `ordem_no_dia` | Posição do registro na página | inteiro | Substitui o horário, que não é anotado na agenda |
| `cliente_id` | Código pseudônimo da cliente | texto (`CLI_###`) | Vale `NAO_IDENTIFICADO` quando o nome está ilegível; a correspondência com os nomes é guardada à parte |
| `categoria` | `unhas`, `cabelo`, `quimica_capilar`, `combinado` ou `nao_informado` | texto | Padronizada a partir das abreviações; fica vazia em bloqueios e dias fechados |
| `n_servicos` | Quantidade de serviços no registro | inteiro | Vale 0 quando o procedimento não foi anotado |
| `situacao` | `ativo`, `rasura`, `bloqueio_lotado` ou `fechado` | texto | `rasura` é um nome riscado na agenda |
| `marcador` | Símbolo ao lado do nome (`circulo`, `asterisco`) | texto | Significado desconhecido; mantido sem interpretação |
| `observacao` | Anotações feitas na transcrição | texto | Não contém nomes de clientes |
