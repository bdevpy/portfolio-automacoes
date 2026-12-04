# 🏋️ Exercícios do Projeto 1

Faça na ordem. Não há respostas prontas aqui de propósito: o objetivo é **você** pensar.
Antes de codar, escreva em português (num papel ou comentário) o que precisa acontecer, passo a passo.

Se travar, peça uma **pista**, não a resposta. 😉

---

## 🟢 Exercício 1: Mude o mundo fictício (Fácil)

A loja começou a vender uma nova categoria: **"Acessórios"**, com preços entre R$ 20 e R$ 150.

**Tarefa:** faça essa categoria aparecer no relatório.

**Antes de mexer, responda:**
- Em qual dos dois arquivos os dados são criados?
- Qual estrutura guarda as categorias e suas faixas de preço?
- Você vai precisar mudar alguma coisa no `relatorio_mensal.py`? Por quê?

**Como saber se deu certo:** rode os dois scripts e confira se "Acessórios" aparece na aba *Vendas por categoria* e no gráfico de barras.

---

## 🟡 Exercício 2: Dinheiro do jeito brasileiro (Intermediário)

No terminal, o resumo aparece assim: `R$ 115,833.42` (padrão americano: vírgula no milhar, ponto nos centavos).
O certo no Brasil é: `R$ 115.833,42`.

**Tarefa:** crie uma função `formatar_reais(valor)` que recebe um número e devolve o texto no formato brasileiro. Use-a nas linhas de `print` do resumo.

**Pistas progressivas (leia uma de cada vez, só se precisar):**
1. Primeiro, gere o texto no formato americano com `f"{valor:,.2f}"`. Depois pense: o que precisa trocar com o quê?
2. Se você trocar `,` por `.` direto, o que acontece com o `.` que já estava lá? Experimente!
3. Que tal usar um caractere "temporário" no meio da troca?

**Como saber se deu certo:** `formatar_reais(1234567.8)` deve devolver `"R$ 1.234.567,80"`.

---

## 🔴 Exercício 3: Os campeões do mês (Desafio)

O gerente quer saber: **quais foram os 3 dias com mais vendas no mês?**

**Tarefa:** adicione uma nova aba chamada **"Top 3 dias"** ao relatório, com o dia e o total vendido, do maior para o menor.

**Pense antes de codar:**
- Já existe alguma tabela no script que tem as vendas de cada dia? Dá para reaproveitar?
- Como ordenar do maior para o menor? (Procure no código onde isso já foi feito.)
- Como pegar só as 3 primeiras linhas de uma tabela do pandas? (Pesquise: "pandas head")
- Onde a nova aba precisa ser escrita? E será que ela vai ficar formatada automaticamente? Por quê?

**Bônus:** adicione um gráfico de barras nessa aba.

---

## ✍️ Técnica de Feynman (obrigatório)

Depois dos exercícios, explique **com suas palavras**, como se fosse para um amigo que não programa:

1. O que faz o `groupby` e por que ele é útil aqui?
2. Por que usamos **duas** bibliotecas (pandas e openpyxl) em vez de uma só?
3. Por que separamos o código em várias funções, em vez de escrever tudo de uma vez?

Mande suas respostas para revisão. 🚀
