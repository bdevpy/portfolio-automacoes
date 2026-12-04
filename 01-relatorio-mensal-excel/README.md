# 📊 Relatório Mensal de Vendas e Despesas em Excel

Automação em Python que transforma uma planilha bruta de transações do mês em um **relatório Excel pronto para a diretoria**, com resumo financeiro, tabelas por categoria e gráficos, em poucos segundos.

> Projeto 1 de 10 do meu portfólio de automações administrativas e logísticas.
> Todos os dados são **fictícios**, gerados pelo próprio projeto.

---

## 🧩 O problema

Todo fim de mês, alguém do administrativo precisa:

1. abrir a planilha com todas as vendas e despesas;
2. filtrar e somar por categoria;
3. calcular lucro e margem;
4. montar gráficos e formatar tudo para apresentar.

Feito à mão, isso leva **cerca de 1 hora** e é fácil errar uma soma ou esquecer uma linha.

## ⏱️ Antes e depois

| | Antes (manual) | Depois (com o script) |
|---|---|---|
| Tempo | ~1 hora | ~2 segundos |
| Erros de soma | Comuns | Nenhum: o cálculo é sempre o mesmo |
| Gráficos | Montados um a um | Gerados automaticamente |
| Formatação | Copiada de um mês para o outro | Padronizada (R$, datas, cabeçalho) |

## 📁 O que o relatório gera

O arquivo `relatorios/relatorio_AAAA_MM.xlsx` tem 5 abas:

| Aba | Conteúdo |
|---|---|
| **Resumo** | Total de vendas, despesas, lucro, margem, quantidade de vendas e ticket médio |
| **Vendas por categoria** | Tabela + gráfico de barras |
| **Despesas por categoria** | Tabela + gráfico de pizza |
| **Evolução diária** | Vendas x despesas por dia + gráfico de linhas |
| **Dados brutos** | Todas as transações, formatadas |

<!-- Coloque aqui um print do relatório aberto no Excel: -->
<!-- ![Relatório gerado](imagens/relatorio.png) -->

## 🗂️ Estrutura de pastas

```
01-relatorio-mensal-excel/
├── dados/
│   └── transacoes_2026_11.csv   # dados fictícios de entrada
├── relatorios/
│   └── relatorio_2026_11.xlsx   # relatório gerado (saída)
├── imagens/                     # prints e GIF para este README
├── gerar_dados.py               # cria os dados fictícios
├── relatorio_mensal.py          # script principal: gera o relatório
├── EXERCICIOS.md                # desafios para praticar
├── requirements.txt             # bibliotecas necessárias
└── README.md
```

## ▶️ Como rodar

Pré-requisito: **Python 3.10 ou mais novo** instalado.

```bash
# 1. Entre na pasta do projeto
cd 01-relatorio-mensal-excel

# 2. (Recomendado) crie e ative um ambiente virtual
python -m venv .venv
# Windows:
.venv\Scripts\activate
# Linux/Mac:
source .venv/bin/activate

# 3. Instale as bibliotecas
pip install -r requirements.txt

# 4. Gere os dados fictícios
python gerar_dados.py

# 5. Gere o relatório
python relatorio_mensal.py
```

Saída esperada no terminal:

```
📂 Lendo dados de: .../dados/transacoes_2026_11.csv
🧮 Calculando totais...
📝 Escrevendo o Excel...
🎨 Formatando e criando gráficos...

===== RESUMO DO MÊS =====
Vendas:    R$   115,833.42
Despesas:  R$    75,552.62
Lucro:     R$    40,280.80
Margem:              34.8%

✅ Relatório salvo em: .../relatorios/relatorio_2026_11.xlsx
```

Para usar outro arquivo de dados, passe o caminho:

```bash
python relatorio_mensal.py caminho/do/meu_arquivo.csv
```

O CSV precisa ter as colunas: `data, tipo, categoria, descricao, valor` (com `tipo` sendo `Venda` ou `Despesa`).

## 🛠️ Tecnologias

- **Python 3**
- **pandas**: leitura, filtros, agrupamentos e tabela dinâmica
- **openpyxl**: formatação do Excel e criação de gráficos nativos

## 💡 O que aprendi

- Ler e validar dados de um CSV com pandas
- Filtrar, agrupar (`groupby`) e criar tabelas dinâmicas (`pivot_table`)
- Escrever várias abas num mesmo Excel
- Formatar células (moeda, porcentagem, datas) e criar gráficos com openpyxl
- Organizar um script em funções com responsabilidades claras

## 🚀 Próximos passos

- Comparar o mês atual com o anterior
- Enviar o relatório por e-mail automaticamente
- Ler os dados direto de um sistema ou banco de dados
