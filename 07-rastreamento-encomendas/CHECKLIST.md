# ✅ Checklist de conclusão de projeto

Use este checklist em **cada um dos 10 projetos**. Copie para a pasta do projeto e marque com `[x]`.
Um projeto só está "pronto" quando todos os itens estiverem marcados.

**Projeto:** 7. Rastreamento de encomendas  **Data de conclusão:** 04/12/2026

## 1. Funciona
- [x] O código roda do zero, numa pasta limpa, seguindo só o README
  - Testado num ambiente virtual novo, instalando só o `requirements.txt` (pandas 3.1): dados gerados, 14 encomendas consultadas e planilha atualizada com cores e aba Resumo
  - Rodado duas vezes seguidas sobre a mesma planilha, sem avisos nem erros
- [x] Testei um caso de erro (ex.: arquivo que não existe) e a mensagem é clara
  - Testado: código inválido, código não encontrado (404), API lenta (timeout + 3 tentativas), API instável (503 e sucesso na 2ª tentativa), API fora do ar (planilha não alterada), chave recusada (401), planilha inexistente, configuração inválida no `.env` e porta da API simulada ocupada
  - Em erro de consulta, o status anterior da linha é mantido

## 2. É seguro para mostrar
- [x] Todos os dados são **fictícios** (nada de empresa, cliente ou pessoa real)
  - Prefixo "TX" e transportadoras inventadas; a API é simulada localmente (explicado no README)
- [x] Não há senha, token ou e-mail pessoal no código
  - URL e token da API real só no `.env` (ignorado pelo Git); o repositório tem apenas o `.env.example`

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
  - Publicado em `portfolio-automacoes/07-rastreamento-encomendas/`
- [ ] Descrição curta e tópicos (tags) preenchidos no GitHub
- [ ] Link adicionado à lista de projetos do portfólio / LinkedIn
