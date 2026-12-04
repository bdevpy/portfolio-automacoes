# 🚚 Rastreamento de Encomendas

Automação em Python que lê a **planilha de encomendas** da empresa, consulta a **API da transportadora** para saber onde está cada uma e **atualiza a própria planilha** com o status, o local, a data da última movimentação e a situação: **no prazo**, **ATRASADA** (em vermelho), **entregue** ou **erro na consulta**.

> Projeto 7 de 10 do meu portfólio de automações administrativas e logísticas.
> Todos os dados são **fictícios**: códigos de rastreio, clientes e transportadoras foram inventados e são gerados por script.

> ⚠️ **O que é simulado:** APIs de rastreio reais (Correios, Jadlog, Loggi...) exigem cadastro e chave de acesso. Para o projeto rodar em qualquer computador sem conta, ele traz uma **transportadora de mentira** (`api_simulada.py`): um mini servidor web local que responde como uma API de verdade (JSON, códigos HTTP 200/400/404/503 e até lentidão). O robô conversa com ela **pela rede, com `requests`**, exatamente como faria com a API real. Para trocar pela real, basta configurar o `.env` (veja abaixo).

---

## 🧩 O problema

Uma loja que envia dezenas de encomendas por semana precisa saber quais estão atrasadas **antes** de o cliente reclamar. Sem automação, alguém abre o site da transportadora, cola código por código, lê o status e anota na planilha. Com 30 encomendas, isso leva **cerca de 40 minutos por dia**, e os atrasos passam despercebidos no meio da lista.

## ⏱️ Antes e depois

| | Antes (manual) | Depois (com o script) |
|---|---|---|
| Consultar 14 encomendas | ~20 min copiando e colando códigos | `python rastrear_encomendas.py`, em segundos |
| Achar as atrasadas | Comparar datas de cabeça, linha por linha | Linha **vermelha** + lista no terminal com dias de atraso |
| Código digitado errado | Só descobre quando o site diz "não encontrado" | Detectado antes de consultar, com explicação |
| Site da transportadora instável | Tenta de novo depois (se lembrar) | Tenta de novo sozinho, esperando 1s, 2s... |
| Histórico da consulta | Nenhum | Data e hora da última consulta em cada linha |

## ⚙️ Como funciona

1. **Lê** `dados/encomendas.xlsx` (código, pedido, cliente, cidade, transportadora, envio e previsão de entrega).
2. **Confere o formato** de cada código (2 letras + 9 números + 2 letras) antes de gastar uma consulta.
3. **Consulta a API** com `requests`, com **timeout** (não espera para sempre) e **novas tentativas** quando a API falha ou demora, com espera crescente (1s, 2s, 4s...).
4. **Interpreta a resposta**: último evento, local e se já foi entregue.
5. **Compara com a previsão**: entregue no prazo, entregue com atraso, no prazo ou **ATRASADA** (com quantos dias).
6. **Atualiza a planilha** com `pandas` + `openpyxl`: novas colunas, cores por situação, datas no formato brasileiro, cabeçalho congelado e uma aba **Resumo**.

### Terminal

![Rastreio no terminal, com atrasadas, erros e novas tentativas](imagens/terminal.png)

### Planilha atualizada

![Planilha com linhas coloridas por situação](imagens/planilha.png)

### 🛡️ Erros tratados (com mensagem clara)

| Situação | O que o robô faz |
|---|---|
| Código em formato inválido | Não consulta; marca "Erro na consulta" com a explicação |
| Código não existe na transportadora (404) | Marca o erro e segue para a próxima |
| API instável (503, 500...) | Tenta de novo até 3 vezes |
| API lenta (timeout) | Desiste após 3 segundos por tentativa; depois marca o erro |
| API fora do ar | Para tudo, explica o que fazer e **não altera a planilha** |
| Chave de acesso errada (401/403) | Para tudo e pede para conferir o `.env` |
| Planilha aberta no Excel | Pede para fechar a planilha e rodar de novo |

Em caso de erro numa encomenda, o status que já estava na planilha **é mantido** (não é apagado).

## 📁 Estrutura

```
07-rastreamento-encomendas/
├── rastrear_encomendas.py   # script principal (consulta a API e atualiza a planilha)
├── api_simulada.py          # transportadora de mentira (mini servidor local)
├── gerar_dados.py           # cria a planilha e os dados da API simulada (fictícios)
├── dados/
│   ├── encomendas.xlsx      # planilha de controle (criada ao rodar, fora do Git)
│   └── api_simulada.json    # o que a transportadora "sabe" (criado ao rodar, fora do Git)
├── imagens/                 # prints usados neste README
├── .env.example             # modelo de configuração para a API real
├── requirements.txt
└── CHECKLIST.md
```

## ▶️ Como rodar

Pré-requisito: **Python 3.10 ou mais novo**.

```bash
# 1. Entre na pasta do projeto
cd 07-rastreamento-encomendas

# 2. Instale as bibliotecas
pip install -r requirements.txt

# 3. Crie a planilha e os dados de exemplo (as datas são calculadas a partir de hoje)
python gerar_dados.py

# 4. Rastreie! (liga a API simulada sozinho; leva uns 15 segundos por causa
#    da encomenda que simula lentidão)
python rastrear_encomendas.py
```

Depois, abra `dados/encomendas.xlsx` no Excel. Para voltar ao início, rode `python gerar_dados.py` de novo.

**Opcional:** para ver a API simulada respondendo no navegador, rode `python api_simulada.py` e abra
<http://localhost:8765/v1/rastreio/TX100000017BR>. Com ela aberta, use `python rastrear_encomendas.py --api http://localhost:8765`.

**Para testar "API fora do ar":** `python rastrear_encomendas.py --api http://localhost:9999` (nenhum servidor nesse endereço).

### Usando a API real de uma transportadora

1. Faça o cadastro na transportadora e pegue o endereço da API e a chave (token).
2. Copie `.env.example` para `.env` e preencha `RASTREIO_API_URL` e `RASTREIO_API_TOKEN`.
3. Cada transportadora responde num formato diferente: adapte a função `interpretar_resposta()` (e, se preciso, o endereço em `consultar_api()`).

A chave **nunca fica no código**: só no `.env`, que está no `.gitignore`.

Para rastrear todo dia sem lembrar, agende o comando no **Agendador de Tarefas** do Windows ou no `cron` do Linux/Mac.

## 🛠️ Tecnologias

- **requests**: fazer os pedidos à API (com timeout e tratamento de erros de rede)
- **pandas**: ler a planilha, juntar os resultados e montar o resumo
- **openpyxl**: cores, formato de data, largura das colunas e cabeçalho congelado
- **python-dotenv**: ler a URL e a chave da API do `.env`
- **http.server** + **threading** (biblioteca padrão): a API simulada
- **re** (biblioteca padrão): validar o formato do código de rastreio

## 💡 O que aprendi

- O que é uma **API**, um pedido **GET**, uma resposta **JSON** e os **códigos HTTP** (200, 400, 401, 404, 503)
- Usar `requests` com **timeout** e diferenciar *timeout*, *falha de conexão* e *erro do servidor*
- Implementar **novas tentativas com espera crescente** (*retry com backoff*)
- Separar erros que afetam **uma** encomenda (segue em frente) de erros que afetam **todas** (para tudo)
- Isolar o "tradutor" da resposta (`interpretar_resposta`) para trocar de API mudando só uma função
- Criar um **servidor simulado** para testar sem depender de serviço externo
- Atualizar uma planilha existente sem perder os dados originais e pintar linhas com `openpyxl`

## 🚀 Próximos passos

- Enviar e-mail automático para o cliente quando a encomenda atrasar (como no [Projeto 2](../02-envio-emails-massa/))
- Consultar várias encomendas em paralelo para ganhar velocidade
- Guardar o histórico de consultas num banco SQLite (como no [Projeto 6](../06-controle-estoque/))
- Mostrar atrasos por transportadora no painel do Projeto 10 (dashboard logístico)
