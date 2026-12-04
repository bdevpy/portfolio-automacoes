# ✅ Checklist de conclusão de projeto

Use este checklist em **cada um dos 10 projetos**. Copie para a pasta do projeto e marque com `[x]`.
Um projeto só está "pronto" quando todos os itens estiverem marcados.

**Projeto:** 9. Conferência de NF-e em XML  **Data de conclusão:** 04/12/2026

## 1. Funciona
- [x] O código roda do zero, numa pasta limpa, seguindo só o README
  - Testado num ambiente virtual novo, instalando só o `requirements.txt` (pandas 3.1, openpyxl 3.1): dados gerados (sempre iguais), 8 notas conferidas e planilha salva em `saida/`
- [x] Testei um caso de erro (ex.: arquivo que não existe) e a mensagem é clara
  - Testado: arquivo de pedidos ausente, coluna faltando, CSV com defeito, quantidade com texto, pasta de notas ausente ou vazia, XML quebrado, XML que não é NF-e, campo obrigatório faltando, nota duplicada, chave de acesso adulterada, totais que não fecham, fornecedor diferente do pedido, nota sem número de pedido, item do pedido que não veio e XML sem namespace

## 2. É seguro para mostrar
- [x] Todos os dados são **fictícios** (nada de empresa, cliente ou pessoa real)
  - Empresas, CNPJs, chaves de acesso e produtos inventados com semente fixa; as notas não têm validade fiscal (explicado no README)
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
  - Publicado em `portfolio-automacoes/09-conferencia-nfe-xml/`
- [ ] Descrição curta e tópicos (tags) preenchidos no GitHub
- [ ] Link adicionado à lista de projetos do portfólio / LinkedIn
