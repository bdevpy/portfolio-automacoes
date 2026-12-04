# 📄 Extração de Dados de PDFs para Excel

Automação em Python que lê uma pilha de **notas fiscais de serviço em PDF**, encontra em cada uma os dados importantes (número, data, fornecedor, CNPJ, descrição e valor) e monta uma **planilha do Excel** pronta para conferência. PDFs com problema não travam nada: vão para uma aba separada, com o motivo explicado.

> Projeto 3 de 10 do meu portfólio de automações administrativas e logísticas.
> Todos os dados são **fictícios**: empresas, CNPJs e valores foram inventados e as notas não têm valor fiscal.

---

## 🧩 O problema

Todo fim de mês, o setor administrativo recebe dezenas de notas fiscais de fornecedores em PDF (limpeza, segurança, manutenção, TI...). Para lançar no controle de contas a pagar, alguém precisa, **para cada nota**:

1. abrir o PDF;
2. procurar o número, a data, o fornecedor, o CNPJ e o valor;
3. copiar e colar cada informação na planilha;
4. conferir se não digitou nenhum número errado.

Com 50 notas, isso leva **cerca de 2 horas**, e um único dígito trocado no valor ou no CNPJ gera dor de cabeça no fechamento.

## ⏱️ Antes e depois

| | Antes (manual) | Depois (com o script) |
|---|---|---|
| Tempo para 50 notas | ~2 horas | segundos |
| Erro de digitação | Acontece | Não existe: o texto é copiado direto do PDF |
| Valor como número somável | Depende de quem digitou | Sempre: `4.370,78` vira `4370.78` |
| Nota ilegível ou incompleta | Passa despercebida | Listada na aba **Problemas**, com o motivo |
| Total do mês | Soma manual | Linha de **TOTAL** com fórmula do Excel |

## ⚙️ Como funciona

```
pdfs/nota_01.pdf ┐
pdfs/nota_02.pdf ┼──► extrair_pdfs.py ──► saida/notas_extraidas_<data>.xlsx
      ...        ┘                           ├── aba "Notas"     (dados extraídos + TOTAL)
                                             └── aba "Problemas" (arquivo + motivo)
```

Para cada PDF, o script:

1. **abre** o arquivo e puxa todo o texto com `pdfplumber`;
2. **procura** cada campo com *expressões regulares* (um "Ctrl+F turbinado"), por exemplo: o que vem depois de `CNPJ:` no formato `00.000.000/0000-00`;
3. **converte** o valor de texto em reais (`4.370,78`) para número (`4370.78`);
4. **anota** a nota na planilha, ou registra o problema e segue para a próxima.

Os dados de exemplo têm **3 problemas de propósito**, para mostrar que o script não trava:

| Arquivo | Problema | O que o script diz |
|---|---|---|
| `nota_04.pdf` | Nota sem o valor total | Campo não encontrado: valor total |
| `nota_07.pdf` | PDF "escaneado" (só imagem, sem texto) | PDF sem texto: provavelmente é uma imagem escaneada |
| `nota_09.pdf` | Arquivo corrompido | PDF ilegível ou corrompido |

### Resultado no terminal

![Saída do script no terminal](imagens/terminal.png)

### Planilha gerada

![Planilha com as abas Notas e Problemas](imagens/planilha.png)

## 📁 Estrutura

```
03-extracao-dados-pdf/
├── extrair_pdfs.py     # script principal (lê os PDFs e gera a planilha)
├── gerar_dados.py      # cria as 10 notas fiscais fictícias em PDF
├── pdfs/               # as notas fiscais (entrada)
├── saida/              # planilhas geradas (criada ao rodar, fora do Git)
├── imagens/            # prints usados neste README
├── requirements.txt
└── CHECKLIST.md
```

## ▶️ Como rodar

Pré-requisito: **Python 3.10 ou mais novo**.

```bash
# 1. Entre na pasta do projeto
cd 03-extracao-dados-pdf

# 2. (Recomendado) crie e ative um ambiente virtual
python -m venv .venv
# Windows:
.venv\Scripts\activate
# Linux/Mac:
source .venv/bin/activate

# 3. Instale as bibliotecas
pip install -r requirements.txt

# 4. (Opcional) recrie as notas fiscais fictícias
python gerar_dados.py

# 5. Extraia os dados
python extrair_pdfs.py
```

A planilha aparece em `saida/`. Para usar com as suas notas, coloque os PDFs na pasta `pdfs/` e, se o modelo de nota for diferente, ajuste os padrões no dicionário `CAMPOS` no começo do `extrair_pdfs.py`.

## 🛠️ Tecnologias

- **Python 3**
- **pdfplumber**: leitura do texto dos PDFs
- **re** (expressões regulares): localizar cada campo dentro do texto
- **pandas** + **openpyxl**: montagem e formatação da planilha do Excel (duas abas, moeda e fórmula de total)
- **fpdf2**: geração das notas fictícias em PDF (só no `gerar_dados.py`)

## 💡 O que aprendi

- Como extrair texto de PDFs e por que PDFs escaneados precisam de OCR
- Escrever expressões regulares para encontrar padrões (datas, CNPJs, valores)
- Converter valores em formato brasileiro para números que o Excel consegue somar
- Criar um erro personalizado (`ProblemaNaNota`) para separar problemas esperados de erros inesperados
- Gerar planilhas com várias abas, formato de moeda e fórmulas
- Não deixar um arquivo ruim parar o processamento dos outros (`try/except` + `continue`)

## 🚀 Próximos passos

- Ler PDFs escaneados com OCR (ex.: `pytesseract`)
- Aceitar modelos de nota de prefeituras diferentes
- Juntar com o [Projeto 1](../01-relatorio-mensal-excel/) para incluir as notas no relatório mensal
