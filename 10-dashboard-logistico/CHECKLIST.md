# ✅ Checklist de conclusão de projeto

Use este checklist em **cada um dos 10 projetos**. Copie para a pasta do projeto e marque com `[x]`.
Um projeto só está "pronto" quando todos os itens estiverem marcados.

**Projeto:** 10. Dashboard logístico  **Data de conclusão:** 04/12/2026

## 1. Funciona
- [x] O código roda do zero, numa pasta limpa, seguindo só o README
  - Testado num ambiente virtual novo, instalando só o `requirements.txt` (pandas 3.1, plotly 7.2): dados gerados (sempre iguais), 236 entregas válidas, painel salvo em `saida/` e conferido no navegador
- [x] Testei um caso de erro (ex.: arquivo que não existe) e a mensagem é clara
  - Testado: arquivo ausente, vazio, CSV com defeito, codificação errada, coluna faltando, nenhuma linha válida, data de referência inválida, só cargas em trânsito, código repetido, data impossível, entrega antes do envio, campo em branco e frete negativo; modo `--observar` testado salvando o CSV com e sem erro

## 2. É seguro para mostrar
- [x] Todos os dados são **fictícios** (nada de empresa, cliente ou pessoa real)
  - Distribuidora, transportadoras, códigos e valores inventados com semente fixa (explicado no README)
- [x] Não há senha, token ou e-mail pessoal no código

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
  - Publicado em `portfolio-automacoes/10-dashboard-logistico/`
- [ ] Descrição curta e tópicos (tags) preenchidos no GitHub
- [ ] Link adicionado à lista de projetos do portfólio / LinkedIn
