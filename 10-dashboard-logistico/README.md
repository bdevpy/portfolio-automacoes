# 📊 Dashboard Logístico

Automação em Python que lê o **histórico de entregas** de uma distribuidora e monta um **painel de indicadores** (dashboard) numa página HTML: **% de entregas no prazo**, **atrasos** por transportadora e por rota, **custo do frete** por rota e por quilo, cargas **em trânsito que já passaram do prazo** e as **linhas do arquivo com erro**. Com `--observar`, o painel **se atualiza sozinho** sempre que a planilha de entregas é salva.

> Projeto 10 de 10 do meu portfólio de automações administrativas e logísticas.
> Todos os dados são **fictícios** e gerados por script.

> ⚠️ **O que é simulado:** a distribuidora, as 4 transportadoras, os códigos, pesos, prazos e valores de frete são **inventados** (240 entregas saindo de São Paulo para 8 capitais, de setembro a novembro de 2026). As regras de prazo e preço foram criadas só para o exemplo.

---

## 🧩 O problema

O setor de expedição anota cada envio numa planilha: quando saiu, por qual transportadora, para onde, quanto custou e quando chegou. Com centenas de linhas, ninguém consegue responder rápido às perguntas que importam: **estamos cumprindo o prazo? Quem atrasa mais? Qual rota está cara demais? Tem carga parada na estrada agora?** O relatório costuma ser montado à mão, uma vez por mês, quando o problema já aconteceu.

## ⏱️ Antes e depois

| | Antes (relatório manual) | Depois (com o painel) |
|---|---|---|
| Montar o relatório do mês | ~3 h com fórmulas e gráficos no Excel | **~3 segundos** |
| Frequência | 1 vez por mês | **A cada vez que a planilha é salva** |
| % no prazo por transportadora | Conta manual, fácil de errar | Automático, com a meta de 90% no gráfico |
| Carga em trânsito já atrasada | Descoberta quando o cliente reclama | Lista do dia, para cobrar a transportadora |
| Linha com erro (data impossível, valor negativo...) | Distorce o resultado sem ninguém ver | Separada, mostrada no painel e fora das contas |
| Compartilhar | Planilha pesada por e-mail | Um arquivo HTML que abre em qualquer navegador |

*(Exemplo fictício: o painel mostrou **79,8% no prazo** contra a meta de 90%, com a "Norte Leve Transportes" em 69,8%, e o frete para Recife custando **R$ 4,04 por kg**, mais que o dobro do Rio de Janeiro.)*

## ⚙️ Como funciona

1. **Lê** `dados/entregas.csv` (uma linha por entrega) e **confere cada linha**: código repetido, data impossível, entrega antes do envio, campo em branco, peso ou frete negativo. Linhas com problema ficam fora das contas e aparecem numa tabela própria.
2. **Classifica cada entrega**: data prevista = envio + prazo prometido. Chegou até a data prevista? **No prazo**. Depois? **Atrasada** (e quantos dias). Sem data de entrega? **Em trânsito**, e se a previsão já passou, **em trânsito (atrasada)**.
3. **Calcula os indicadores** com `pandas` (`groupby` por rota, por transportadora e por semana).
4. **Desenha os gráficos** com `plotly` (passando o mouse aparecem os detalhes) e junta tudo numa página HTML em `saida/dashboard_logistico.html`. A página funciona **sem internet** e sem servidor.
5. **Atualização automática** (`--observar`): o script olha a "hora da última modificação" do CSV a cada 5 segundos. Mudou? Refaz o painel, e a página aberta no navegador se recarrega sozinha.

### Painel

Cartões no topo com os números principais (borda vermelha = precisa de atenção), 4 gráficos e as tabelas de resumo por rota, cargas atrasadas na estrada e linhas com problema.

![Dashboard com os indicadores de prazo, atraso e custo por rota](imagens/dashboard.png)

### Terminal

![Saída do script no terminal com o resumo dos indicadores](imagens/terminal.png)

### 🛡️ Erros tratados (com mensagem clara)

| Situação | O que o robô faz |
|---|---|
| Arquivo de entregas não existe | Para e diz como criar (`python gerar_dados.py`) |
| Arquivo vazio, CSV com defeito ou salvo em outra codificação | Explica o problema e como salvar do Excel |
| Falta uma coluna | Diz quais colunas faltam e quais são esperadas |
| Código repetido (entrega lançada duas vezes) | Conta só a primeira e avisa |
| Data impossível (ex.: 31/11) ou entrega antes do envio | Linha fica fora das contas e aparece no painel |
| Destino/transportadora em branco, peso ou frete inválido | Idem, com o motivo |
| Nenhuma linha válida | Para e mostra o formato esperado |
| Ainda nada entregue (só cargas em trânsito) | Mostra "—" no % no prazo, sem quebrar |
| Arquivo com erro no modo `--observar` | Avisa e **continua observando** até corrigirem |

## 📁 Estrutura

```
10-dashboard-logistico/
├── dashboard_logistico.py   # script principal (lê, confere, calcula e gera o painel)
├── gerar_dados.py           # cria o histórico de entregas (fictício, sempre igual)
├── dados/
│   └── entregas.csv         # 241 linhas, 5 com problemas de propósito
├── saida/                   # dashboard gerado (fora do Git)
├── imagens/                 # prints usados neste README
├── requirements.txt
└── CHECKLIST.md
```

## ▶️ Como rodar

Pré-requisito: **Python 3.10 ou mais novo**.

```bash
# 1. Entre na pasta do projeto
cd 10-dashboard-logistico

# 2. Instale as bibliotecas
pip install -r requirements.txt

# 3. (Opcional) Recrie os dados de exemplo
python gerar_dados.py

# 4. Gere o painel e abra no navegador
python dashboard_logistico.py --abrir
```

**Atualização automática:** rode `python dashboard_logistico.py --observar --abrir`, depois abra `dados/entregas.csv`, mude ou acrescente uma entrega e salve. Em poucos segundos o painel no navegador muda sozinho. Para parar, aperte `Ctrl+C`.

**Outras opções:**
- `--arquivo minhas_entregas.csv` usa outro arquivo (mesmas colunas: `codigo, data_envio, prazo_dias, data_entrega, transportadora, origem, destino, peso_kg, valor_frete`; datas como `05/09/2026`; deixe `data_entrega` vazia para carga em trânsito).
- `--data-referencia 03/12/2026` define o "hoje" para saber quais cargas em trânsito já atrasaram (o padrão é a última data do arquivo).
- Para testar um erro: `python dashboard_logistico.py --arquivo nao_existe.csv`.

## 🛠️ Tecnologias

- **pandas**: ler o CSV, calcular datas previstas e agrupar por rota, transportadora e semana (`groupby`, `crosstab`)
- **plotly**: gráficos interativos (valores ao passar o mouse) exportados para HTML
- **HTML + CSS**: a página do painel, com cartões e tabelas, montada pelo próprio Python
- **pathlib / time / webbrowser** (biblioteca padrão): vigiar o arquivo e abrir o navegador

## 💡 O que aprendi

- O que são **indicadores logísticos** (OTD/% no prazo, atraso médio, custo por entrega e por kg) e como calcular cada um
- Fazer contas com **datas** (envio + prazo = data prevista; diferença em dias = atraso)
- **Agrupar** dados com pandas para comparar transportadoras e rotas
- Montar **gráficos interativos** e uma página HTML sem precisar de servidor
- **Validar dados** antes de calcular, para um erro de digitação não distorcer o resultado
- Fazer um programa que **fica de olho num arquivo** e se atualiza sozinho

## 🚀 Próximos passos

- Trazer o status das encomendas direto do Projeto 7 (rastreamento) e o custo das rotas do Projeto 8
- Mostrar no painel o valor cobrado a mais nas NF-e (Projeto 9)
- Filtros por período e por transportadora na própria página
- Mandar o painel por e-mail toda segunda-feira (juntando com o Projeto 2)
