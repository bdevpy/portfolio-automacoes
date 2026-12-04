# ✅ Checklist de conclusão de projeto

Use este checklist em **cada um dos 10 projetos**. Copie para a pasta do projeto e marque com `[x]`.
Um projeto só está "pronto" quando todos os itens estiverem marcados.

**Projeto:** 6. Controle de estoque com alerta  **Data de conclusão:** 04/12/2026

## 1. Funciona
- [x] O código roda do zero, numa pasta limpa, seguindo só o README
  - Testado num ambiente virtual novo, instalando só o `requirements.txt`: banco criado, entradas, saídas, histórico, alertas e e-mail em modo teste
  - Envio real testado com um servidor de e-mail local (o alerta chegou com acentos corretos)
- [x] Testei um caso de erro (ex.: arquivo que não existe) e a mensagem é clara
  - Testado: produto inexistente, quantidade negativa, zero e "dez", saída maior que o estoque, banco não encontrado, `.env` sem servidor e servidor fora do ar

## 2. É seguro para mostrar
- [x] Todos os dados são **fictícios** (nada de empresa, cliente ou pessoa real)
- [x] Não há senha, token ou e-mail pessoal no código
  - Configurações só no `.env` (ignorado pelo Git); o repositório tem apenas o `.env.example`

## 3. Está documentado
- [x] README com: problema, antes e depois, como rodar, tecnologias
- [x] `requirements.txt` com as bibliotecas usadas
- [x] Pelo menos 1 print ou GIF do resultado na pasta `imagens/` e no README

## 4. Eu aprendi de verdade
- [ ] Fiz os exercícios do `EXERCICIOS.md` sozinho *(fase de estudo, depois dos 10 projetos)*
- [ ] Expliquei o projeto **com minhas palavras** (Técnica de Feynman)
- [ ] Sei responder: "Que problema isso resolve e quanto tempo economiza?"

## 5. Está publicado
- [x] Repositório criado no GitHub com nome claro (ex.: `relatorio-mensal-excel`)
  - Publicado em `portfolio-automacoes/06-controle-estoque/`
- [ ] Descrição curta e tópicos (tags) preenchidos no GitHub
- [ ] Link adicionado à lista de projetos do portfólio / LinkedIn
