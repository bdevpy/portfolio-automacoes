# 🧾 Conferência de NF-e em XML

Automação em Python que lê as **notas fiscais eletrônicas (NF-e, arquivos XML)** enviadas pelos fornecedores e confere cada uma contra o **pedido de compra**: se o pedido existe, se o fornecedor é o mesmo, se cada produto foi pedido e se **quantidade e preço** são os combinados. No fim, mostra quais notas estão **aprovadas**, quais têm **divergência** (e quanto foi cobrado a mais) e quais **pedidos ainda esperam nota**, tudo numa planilha colorida.

> Projeto 9 de 10 do meu portfólio de automações administrativas e logísticas.
> Todos os dados são **fictícios** e gerados por script.

> ⚠️ **O que é simulado:**
> - Empresas, CNPJs, chaves de acesso, números de nota e produtos são **inventados**. As notas **não têm validade fiscal**: não foram assinadas nem autorizadas pela Sefaz.
> - Os XMLs seguem o **formato oficial da NF-e** (mesmas etiquetas: `nNF`, `emit`, `det/prod`, `qCom`, `vUnCom`, `ICMSTot`, `compra/xPed`...), mas numa versão **simplificada**, só com os campos usados na conferência. O script também lê XMLs reais completos, porque procura apenas essas etiquetas.
> - Para simplificar, o código do produto no pedido é o mesmo código usado pelo fornecedor na nota.

---

## 🧩 O problema

No recebimento de mercadorias, alguém precisa pegar cada nota fiscal, abrir o pedido de compra e conferir **linha por linha**: veio o produto certo? Na quantidade pedida? Pelo preço combinado? Com dezenas de notas por dia, isso toma horas, e um erro passa batido com facilidade: a empresa acaba **pagando a mais** ou aceitando produto que não pediu.

## ⏱️ Antes e depois

| | Antes (conferência manual) | Depois (com o robô) |
|---|---|---|
| Conferir 8 notas (18 itens) | ~40 min, abrindo nota e pedido lado a lado | **menos de 1 segundo** |
| Preço acima do combinado | Passa se ninguém fizer a conta | Detectado, com o valor a mais |
| Produto que não foi pedido | Entra no estoque e é pago | Detectado e separado |
| Quantidade diferente | Depende da atenção do conferente | Detectada, com o impacto em R$ |
| Arquivo XML com defeito | Descoberto só na hora de lançar | Avisado, sem parar as outras notas |
| Pedido sem nota | Planilha paralela de controle | Lista automática de "aguardando nota" |

*(Exemplo fictício: o robô encontrou **R$ 1.256,00 cobrados a mais** em 3 das 8 notas.)*

## ⚙️ Como funciona

1. **Lê os pedidos** de `dados/pedidos_compra.csv` (uma linha por item: pedido, fornecedor, CNPJ, produto, quantidade e preço combinado).
2. **Lê cada XML** da pasta `notas/` com o `xml.etree.ElementTree` (biblioteca padrão do Python): número da nota, emitente, pedido citado (`<xPed>`), itens e totais.
3. **Confere cada nota**:
   - chave de acesso válida (dígito verificador "módulo 11") e nota não repetida;
   - contas da própria nota (soma dos itens = total dos produtos; produtos + frete − desconto = total da nota);
   - pedido existe e é do mesmo fornecedor (CNPJ);
   - **item por item**: está no pedido? quantidade e preço batem? (tolerância de 1 centavo);
   - itens do pedido que não vieram na nota.
4. **Calcula o impacto** de cada divergência em R$ (ex.: preço R$ 160 maior × 2 unidades = R$ 320 a mais).
5. **Salva** a planilha `saida/conferencia_nfe_AAAA-MM-DD_HHMM.xlsx`.

### Terminal

![Saída do script no terminal com as notas aprovadas e divergentes](imagens/terminal.png)

### Planilha

Abas: **Resumo das notas** (verde = aprovada, amarelo = divergente, vermelho = não conferida), **Itens conferidos** (pedido × nota, item por item), **Divergências** (com o impacto em R$) e **Pedidos** (faturado ou aguardando nota).

![Planilha com o resumo das notas e a lista de divergências](imagens/planilha.png)

### 🛡️ Erros tratados (com mensagem clara)

| Situação | O que o robô faz |
|---|---|
| Arquivo de pedidos ou pasta de notas não existe | Para e diz o que falta e como criar |
| Falta uma coluna no CSV de pedidos | Diz quais colunas faltam e quais são esperadas |
| CSV com defeito ou quantidade/preço com texto | Diz o arquivo, a linha e o valor errado |
| XML quebrado (download incompleto) | Marca a nota como "não conferida", com linha e coluna do defeito, e segue para a próxima |
| XML que não é NF-e ou sem campo obrigatório | Marca como "não conferida" e explica o motivo |
| Mesma nota enviada duas vezes | Detecta pela chave de acesso e não conta duas vezes |
| Chave de acesso alterada | Avisa que o dígito verificador não confere |
| Pedido citado não existe / nota sem pedido | Marca como "não conferida" para análise |
| CNPJ do emitente diferente do pedido | Aponta os dois CNPJs |
| Planilha aberta no Excel | Pede para fechar e rodar de novo |

## 📁 Estrutura

```
09-conferencia-nfe-xml/
├── conferir_nfe.py          # script principal (lê, confere e gera a planilha)
├── gerar_dados.py           # cria os pedidos e os XMLs de exemplo (fictícios, sempre iguais)
├── dados/
│   └── pedidos_compra.csv   # 7 pedidos de compra, 18 itens
├── notas/                   # 8 NF-e em XML (5 com problemas de propósito)
├── saida/                   # planilhas geradas (fora do Git)
├── imagens/                 # prints usados neste README
├── requirements.txt
└── CHECKLIST.md
```

## ▶️ Como rodar

Pré-requisito: **Python 3.10 ou mais novo**.

```bash
# 1. Entre na pasta do projeto
cd 09-conferencia-nfe-xml

# 2. Instale as bibliotecas
pip install -r requirements.txt

# 3. (Opcional) Recrie os dados de exemplo
python gerar_dados.py

# 4. Confira as notas!
python conferir_nfe.py
```

Depois, abra a planilha que aparece na pasta `saida/`.

**Usando as suas notas:** coloque os XMLs numa pasta e rode `python conferir_nfe.py --pasta minha_pasta --pedidos meus_pedidos.csv`. O CSV de pedidos precisa das colunas `numero_pedido, fornecedor, cnpj_fornecedor, codigo_produto, descricao, quantidade, valor_unitario`.

**Para testar um erro:** `python conferir_nfe.py --pasta nao_existe`.

## 🛠️ Tecnologias

- **xml.etree.ElementTree** (biblioteca padrão): ler o XML da NF-e e procurar etiquetas com `find()` e `findall()`
- **pandas**: ler o CSV de pedidos, filtrar por pedido, agrupar e montar as tabelas
- **openpyxl**: cores por situação, formato de dinheiro e cabeçalho congelado na planilha

## 💡 O que aprendi

- Como é organizado um **XML** (etiquetas, atributos, namespace) e como navegar nele com o ElementTree
- A estrutura de uma **NF-e**: identificação, emitente, itens, totais e o pedido de compra
- Validar um **dígito verificador** (módulo 11), a mesma ideia do CPF e do código de barras
- Comparar dois conjuntos de dados (pedido × nota) e transformar cada diferença em **impacto financeiro**
- Separar erros que **param o programa** dos que só afetam **uma nota** (o robô segue com as outras)
- Usar dicionários para achar itens rápido e conjuntos para descobrir "o que faltou"

## 🚀 Próximos passos

- Ler os XMLs direto da caixa de e-mail do setor fiscal (juntando com o Projeto 2)
- Usar uma tabela "de-para" quando o código do fornecedor for diferente do nosso
- Conferir também impostos (ICMS, IPI) e a data de entrega prevista
- Levar o resultado da conferência para o painel do Projeto 10 (dashboard logístico)
