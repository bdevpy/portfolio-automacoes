# 📦 Controle de Estoque com Alerta

Automação em Python que controla o estoque de um almoxarifado num **banco de dados SQLite**: registra **entradas e saídas**, guarda o **histórico** de cada movimentação, aponta os produtos **abaixo do estoque mínimo** e monta um **e-mail de alerta** para o setor de Compras, já com a sugestão de quanto comprar e quanto vai custar.

> Projeto 6 de 10 do meu portfólio de automações administrativas e logísticas (o primeiro de logística).
> Todos os dados são **fictícios**: produtos, SKUs e fornecedores foram inventados e são gerados por script.

---

## 🧩 O problema

Em muitas empresas o estoque é controlado numa planilha que várias pessoas editam. Alguém tira 15 rolos de fita e esquece de anotar; ninguém percebe que as etiquetas acabaram até o dia em que a expedição para. Aí a compra é feita **às pressas**, mais cara, e os pedidos atrasam.

Conferir a planilha produto por produto para descobrir o que precisa ser comprado leva **cerca de 30 minutos por dia**, e depende de alguém lembrar de fazer.

## ⏱️ Antes e depois

| | Antes (planilha manual) | Depois (com o script) |
|---|---|---|
| Registrar uma saída | Abrir a planilha, achar a linha, fazer a conta | `python controle_estoque.py saida FT-010 15` |
| Saber o que comprar | ~30 min conferindo linha por linha | `alertas`, em 1 segundo, do mais crítico ao menos |
| Avisar Compras | Mensagem escrita à mão (quando alguém lembra) | E-mail pronto, com quantidade sugerida e custo |
| Saída maior que o estoque | A planilha aceita e o estoque fica negativo | O script recusa e explica: "só há 0 em estoque" |
| Quem tirou o quê e quando | Ninguém sabe | Histórico de todas as movimentações |

## ⚙️ Como funciona

O banco `dados/estoque.db` tem duas tabelas:

- **produtos**: a "prateleira" (SKU, nome, fornecedor, quantidade atual, estoque mínimo, custo);
- **movimentacoes**: o "caderno" com cada entrada e saída (data, SKU, quantidade, observação). Nada é apagado, só acrescentado.

A cada entrada ou saída, o script **valida** o pedido, **atualiza** a quantidade e **anota** a movimentação, tudo numa única transação: ou as duas coisas acontecem, ou nenhuma. Se a saída deixar o produto abaixo do mínimo, ele avisa na hora.

O alerta usa o **pandas** para filtrar os produtos abaixo do mínimo, ordenar do mais crítico (prateleira vazia) para o menos crítico e calcular a **sugestão de compra** (voltar a 2x o estoque mínimo) e o custo dela.

### Alertas e erros tratados no terminal

![Alertas, saída registrada e erros com mensagem clara](imagens/terminal.png)

### E-mail de alerta (modo teste)

![E-mail de alerta mostrado no modo teste](imagens/alerta_email.png)

### 🔒 Segurança

- **Modo teste por padrão**: `alerta-email` só mostra o e-mail e salva uma prévia (`.eml`) em `alertas/`. Só envia com `--enviar`.
- **Senha nunca no código**: as configurações do e-mail ficam num arquivo `.env` (fora do Git). O repositório só tem o modelo `.env.example`.
- **Erros com mensagem clara**, sem travar com texto técnico: produto inexistente, quantidade negativa, zero ou que não é número, saída maior que o estoque, banco não encontrado e servidor de e-mail não configurado ou fora do ar.
- O próprio banco tem regras (`CHECK`) que recusam estoque negativo, como uma segunda trava.

## 📁 Estrutura

```
06-controle-estoque/
├── controle_estoque.py   # script principal (entradas, saídas, alertas, e-mail)
├── gerar_dados.py        # cria produtos.csv e o banco estoque.db com dados fictícios
├── dados/
│   ├── produtos.csv      # 15 produtos fictícios (6 abaixo do mínimo de propósito)
│   └── estoque.db        # banco SQLite (criado ao rodar, fora do Git)
├── alertas/              # prévias dos e-mails de alerta (criada ao rodar, fora do Git)
├── imagens/              # prints usados neste README
├── .env.example          # modelo das configurações de e-mail
├── requirements.txt
└── CHECKLIST.md
```

## ▶️ Como rodar

Pré-requisito: **Python 3.10 ou mais novo**.

```bash
# 1. Entre na pasta do projeto
cd 06-controle-estoque

# 2. Instale as bibliotecas
pip install -r requirements.txt

# 3. Crie o banco de exemplo (pode rodar de novo para voltar ao início)
python gerar_dados.py

# 4. Use o controle de estoque
python controle_estoque.py listar                          # todos os produtos
python controle_estoque.py entrada CX-002 100 --obs "NF 5600"
python controle_estoque.py saida FT-010 15 --obs "Pedido 1302"
python controle_estoque.py historico                       # últimas movimentações
python controle_estoque.py historico FT-010                # só de um produto
python controle_estoque.py alertas                         # só os abaixo do mínimo
python controle_estoque.py alerta-email                    # MODO TESTE: mostra, não envia
python controle_estoque.py --help                          # todos os comandos
```

### Enviando o alerta de verdade

1. Copie `.env.example` para `.env`.
2. Preencha o servidor de e-mail, o login e o destinatário (`ALERTA_PARA`). No Gmail, use uma **senha de app**.
3. Rode:

```bash
python controle_estoque.py alerta-email --enviar
```

Para receber o alerta todo dia sem lembrar de rodar, agende esse comando no **Agendador de Tarefas** do Windows ou no `cron` do Linux/Mac.

## 🛠️ Tecnologias

- **sqlite3** (biblioteca padrão): banco de dados num único arquivo, com transações e regras de validação
- **pandas**: ler o banco como tabela, filtrar, ordenar e calcular a sugestão de compra
- **smtplib** + **email** (biblioteca padrão): montar e enviar o e-mail de alerta
- **python-dotenv**: ler as configurações do `.env`, sem senha no código
- **argparse** (biblioteca padrão): comandos no terminal (`entrada`, `saida`, `alertas`...)

## 💡 O que aprendi

- Criar um banco SQLite com tabelas, chave primária, chave estrangeira e regras `CHECK`
- Usar comandos SQL (`SELECT`, `INSERT`, `UPDATE`, `JOIN`) com parâmetros `?`, evitando *SQL injection*
- Usar **transações** para que duas alterações aconteçam juntas ou nenhuma aconteça
- Criar meus próprios erros (`ErroEstoque`) para separar "pedido inválido" de "falha inesperada"
- Ler dados do banco com `pandas.read_sql_query` e criar colunas calculadas
- Fazer um programa com vários comandos (subcomandos do `argparse`)
- Manter senhas fora do código com `.env` e criar um modo teste antes de enviar e-mails

## 🚀 Próximos passos

- Importar entradas direto das notas fiscais em XML (ligação com o Projeto 9)
- Comando para cadastrar e editar produtos
- Exportar o estoque e o histórico para Excel (como no [Projeto 1](../01-relatorio-mensal-excel/))
- Mostrar o estoque num painel (Projeto 10, dashboard logístico)
