# 📧 Envio de E-mails em Massa com Anexo

Automação em Python que envia **e-mails de cobrança personalizados** para uma lista de clientes, cada um com **a sua fatura em PDF anexada**, e gera um **relatório** do que foi enviado, pulado ou deu erro.

> Projeto 2 de 10 do meu portfólio de automações administrativas e logísticas.
> Todos os dados são **fictícios**. Os e-mails usam o domínio `example.com`, reservado para testes: ninguém real recebe nada.

---

## 🧩 O problema

Todo mês, o financeiro precisa avisar dezenas de clientes sobre faturas em aberto. À mão, para **cada** cliente, alguém:

1. abre o e-mail e copia o texto padrão;
2. troca o nome, o valor, o número da fatura e o vencimento;
3. procura o PDF certo na pasta e anexa;
4. confere o endereço e envia;
5. anota numa planilha quem já recebeu.

Com 50 clientes, isso leva **cerca de 2 horas**, e é fácil anexar a fatura errada ou errar um valor.

## ⏱️ Antes e depois

| | Antes (manual) | Depois (com o script) |
|---|---|---|
| Tempo para 50 clientes | ~2 horas | ~1 minuto |
| Anexo errado ou esquecido | Acontece | Impossível: o anexo vem da mesma linha do cliente |
| E-mail digitado errado | Só descobre quando volta | Conferido **antes** de enviar |
| Controle de quem recebeu | Planilha manual | Relatório CSV gerado automaticamente |
| Testar antes de enviar | Não dá | **Modo teste** mostra tudo sem enviar nada |

## ⚙️ Como funciona

```
dados/clientes.csv ──┐
modelos/cobranca.txt ┼──► enviar_emails.py ──► e-mails enviados (ou prévias .eml)
anexos/fatura_*.pdf ─┘            │
                                  └──► relatorios/envios_*.csv (enviado / pulado / erro)
```

Para cada cliente, o script:

1. **confere** o e-mail e se o PDF existe (se algo estiver errado, pula e anota o motivo);
2. **preenche** o modelo trocando `$nome`, `$valor`, `$vencimento`... pelos dados do cliente;
3. **anexa** a fatura em PDF;
4. **envia** (modo real) ou **mostra e salva uma prévia** (modo teste).

Os dados de exemplo têm **2 problemas de propósito** (um e-mail sem `@` e um anexo que não existe) para mostrar que o script não trava: ele pula esses clientes e segue com os outros.

![Saída do modo teste](imagens/modo_teste.png)

## 🗂️ Estrutura de pastas

```
02-envio-emails-massa/
├── dados/
│   └── clientes.csv        # lista fictícia de clientes (entrada)
├── anexos/
│   └── fatura_001.pdf ...  # faturas fictícias em PDF
├── modelos/
│   └── cobranca.txt        # texto do e-mail com os "espaços em branco"
├── imagens/                # prints para este README
├── gerar_dados.py          # cria os clientes e as faturas fictícias
├── enviar_emails.py        # script principal
├── .env.example            # modelo de configuração do servidor (sem senha real)
├── CHECKLIST.md            # checklist de conclusão do projeto
├── requirements.txt
└── README.md
```

## ▶️ Como rodar

Pré-requisito: **Python 3.10 ou mais novo**.

```bash
# 1. Entre na pasta do projeto
cd 02-envio-emails-massa

# 2. (Recomendado) crie e ative um ambiente virtual
python -m venv .venv
# Windows:
.venv\Scripts\activate
# Linux/Mac:
source .venv/bin/activate

# 3. Instale as bibliotecas
pip install -r requirements.txt

# 4. Gere os clientes e as faturas fictícias
python gerar_dados.py

# 5. Rode no MODO TESTE (não envia nada, não precisa de conta de e-mail)
python enviar_emails.py
```

No modo teste você vê cada e-mail na tela, e uma cópia de cada um fica em `previas/` no formato `.eml`, que abre no Outlook ou Thunderbird exatamente como o cliente receberia.

### Enviando de verdade

1. Copie `.env.example` para um arquivo chamado `.env`.
2. Preencha com os dados do seu servidor de e-mail (no Gmail, use uma *senha de app*).
3. Troque os e-mails de `dados/clientes.csv` por endereços **seus**, de teste.
4. Rode:

```bash
python enviar_emails.py --enviar
```

> 🔒 A senha fica **só** no arquivo `.env`, que está no `.gitignore` e nunca vai para o GitHub.

### Testando o envio real sem conta de e-mail

Dá para simular um servidor de e-mail no próprio computador:

```bash
pip install aiosmtpd
python -m aiosmtpd -n -l 127.0.0.1:1025      # deixe rodando em um terminal
```

E no `.env`: `SMTP_HOST=127.0.0.1`, `SMTP_PORTA=1025`, `SMTP_TLS=nao` e usuário/senha vazios. Os e-mails "chegam" nesse servidor de mentira e aparecem no terminal dele.

## ✏️ Personalizando o e-mail

Edite `modelos/cobranca.txt`. A **primeira linha** é o assunto; o resto é o corpo.
Qualquer coluna do CSV pode ser usada com `$` na frente: `$nome`, `$empresa`, `$valor`, `$vencimento`, `$numero_fatura`, `$descricao`.

Para escrever um cifrão de verdade (como em `R$`), use `$$`: no modelo está `R$$ $valor`, que vira `R$ 3.159,39`.

## 🛠️ Tecnologias

- **Python 3** (biblioteca padrão):
  - `smtplib`: conexão e envio pelo servidor de e-mail
  - `email` (`EmailMessage`): montagem da mensagem e do anexo
  - `string.Template`: preenchimento do modelo
  - `csv`: leitura da lista de clientes e escrita do relatório
- **python-dotenv**: leitura das configurações do arquivo `.env`
- **fpdf2**: geração das faturas fictícias em PDF (só no `gerar_dados.py`)

## 💡 O que aprendi

- Como um e-mail é montado por dentro (remetente, destinatário, assunto, corpo e anexos)
- Enviar e-mails com `smtplib`, usando conexão criptografada (STARTTLS) e login
- Manter senhas **fora do código** com variáveis de ambiente e `.env`
- Criar textos personalizados a partir de um modelo
- Validar dados antes de agir e tratar erros sem parar o programa inteiro (`try/except`, `continue`)
- A importância de um **modo teste** em automações que não têm "desfazer"

## 🚀 Próximos passos

- Enviar e-mails em HTML (com logo e cores)
- Mandar só para quem tem fatura vencida ou vencendo nos próximos dias
- Juntar com o [Projeto 1](../01-relatorio-mensal-excel/) para enviar o relatório mensal automaticamente
