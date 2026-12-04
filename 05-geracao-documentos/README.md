# 📄 Gerador Automático de Documentos (Word e PDF)

Automação em Python que lê uma planilha de clientes e preenche **modelos de documento** (contrato, recibo e declaração) com os dados de cada um, gerando cada documento em **Word (.docx)** e em **PDF**. Pedidos com problema (campo vazio, modelo que não existe, valor errado) não travam o programa: aparecem num **resumo** com o motivo.

> Projeto 5 de 10 do meu portfólio de automações administrativas e logísticas.
> Todos os dados são **fictícios**: empresas, CNPJs, endereços e pessoas foram inventados.

---

## 🧩 O problema

Todo mês o setor administrativo precisa emitir contratos, recibos e declarações. O processo manual é sempre o mesmo: abrir o documento do mês passado, **trocar nome, CNPJ, endereço, valor e data** à mão, salvar com outro nome e exportar para PDF.

Com dezenas de clientes, isso leva **horas**, e um erro de cópia (o CNPJ de um cliente no contrato de outro, um valor esquecido do mês anterior) pode virar um problema jurídico ou financeiro.

## ⏱️ Antes e depois

| | Antes (manual) | Depois (com o script) |
|---|---|---|
| Tempo para 12 documentos | ~1 a 2 horas | segundos |
| Formatos | Word, e depois "Salvar como PDF" um por um | Word **e** PDF de uma vez |
| Dado faltando (ex.: sem CNPJ) | Documento sai com espaço em branco ou dado antigo | Documento **não é gerado** e o motivo aparece no resumo |
| Padrão de valores e datas | Cada um escreve de um jeito | `R$ 1.850,00` e `4 de dezembro de 2026` sempre |
| Nome dos arquivos | `contrato final (2).docx` | `contrato_001_alfa_comercio_de_alimentos_ltda.pdf` |
| Saber o que foi emitido | Ninguém lembra | Resumo em CSV (abre no Excel) |

## ⚙️ Como funciona

1. **Planilha** (`dados/clientes.csv`): uma linha por documento, com o tipo (`contrato`, `recibo` ou `declaracao`) e os dados do cliente.
2. **Modelos** (`modelos/*.txt`): textos com espaços em branco marcados com `$`, por exemplo:

   ```text
   # RECIBO Nº $numero

   Recebemos de $cliente, CNPJ $cnpj, a importância de $valor, referente a $servico.

   São Paulo, $data_hoje.
   ```

   Regras: `# ` é o título, `## ` é um subtítulo (ex.: uma cláusula) e uma linha em branco separa os parágrafos. Para criar um tipo novo de documento, basta criar `modelos/novo_tipo.txt`, **sem mexer no código**.
3. **O script**, para cada linha da planilha:
   - escolhe o modelo pelo tipo;
   - formata o valor (`1850.00` vira `R$ 1.850,00`), confere o formato do CNPJ e escreve a data de hoje por extenso;
   - preenche o modelo; se algum campo usado no modelo estiver vazio, o documento **não é gerado**;
   - salva em `saida/word/` e `saida/pdf/`;
   - anota o resultado no resumo.

### Erros tratados

| Situação | Mensagem |
|---|---|
| Campo vazio na planilha | `campo faltando: 'cnpj' está vazio na planilha` |
| Tipo sem modelo | `modelo ausente: não existe modelos/procuracao.txt (disponíveis: ...)` |
| Valor que não é número | `valor inválido: 'mil reais' não é um número (use 1850.00)` |
| CNPJ fora do formato | `CNPJ inválido: '123' (formato esperado 00.000.000/0000-00)` |
| Arquivo aberto no Word | `não foi possível salvar '...': o arquivo está aberto em outro programa?` |
| Planilha ou pasta de modelos não existe | O programa para e explica o que fazer |

A planilha de exemplo tem **3 pedidos com problema de propósito** (4, 8 e 11) para mostrar esse tratamento.

### Resultado no terminal

![Saída do script no terminal](imagens/terminal.png)

### Um dos contratos gerados (PDF)

![Contrato gerado em PDF](imagens/contrato_pdf.png)

## 📁 Estrutura

```
05-geracao-documentos/
├── gerar_documentos.py   # script principal (preenche os modelos e salva em Word e PDF)
├── gerar_dados.py        # cria a planilha dados/clientes.csv com 12 pedidos fictícios
├── dados/
│   └── clientes.csv      # a lista de documentos a emitir
├── modelos/
│   ├── contrato.txt
│   ├── recibo.txt
│   └── declaracao.txt
├── saida/                # criada ao rodar (fora do Git)
│   ├── word/             # os .docx
│   ├── pdf/              # os .pdf
│   └── resumo_AAAA-MM-DD_HHMM.csv
├── imagens/              # prints usados neste README
├── requirements.txt
└── CHECKLIST.md
```

## ▶️ Como rodar

Pré-requisito: **Python 3.10 ou mais novo**.

```bash
# 1. Entre na pasta do projeto
cd 05-geracao-documentos

# 2. Instale as bibliotecas
pip install -r requirements.txt

# 3. Crie a planilha de exemplo (opcional: ela já vem pronta no repositório)
python gerar_dados.py

# 4. Gere os documentos
python gerar_documentos.py
```

Os documentos aparecem em `saida/word/` e `saida/pdf/`, e o resumo em `saida/` (abre no Excel). Para usar com os seus dados, edite `dados/clientes.csv` (separado por `;`) e os textos em `modelos/`.

## 🛠️ Tecnologias

- **python-docx**: cria os documentos do Word
- **reportlab**: cria os PDFs
- **string.Template**: preenche os espaços `$campo` dos modelos
- **csv**: lê a planilha e grava o resumo
- **re** + **unicodedata**: confere o CNPJ e limpa os nomes dos arquivos
- **pathlib**, **datetime**, **sys** (biblioteca padrão)

## 💡 O que aprendi

- Separar **dados** (planilha), **modelo** (texto) e **código**: dá para mudar o texto do contrato sem programar
- Criar arquivos Word e PDF pelo Python
- Formatar valores e datas no padrão brasileiro
- Validar dados antes de usar e criar erros com mensagens claras
- Continuar o trabalho mesmo quando um item dá erro, e registrar tudo num resumo

## 🚀 Próximos passos

- Escrever o valor por extenso ("mil oitocentos e cinquenta reais")
- Juntar com o [Projeto 2](../02-envio-emails-massa/) para enviar cada PDF por e-mail ao cliente
- Usar um modelo `.docx` com logotipo da empresa no lugar do `.txt`
- Assinatura digital dos PDFs
