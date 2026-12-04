# ✅ Checklist de conclusão de projeto

Use este checklist em **cada um dos 10 projetos**. Copie para a pasta do projeto e marque com `[x]`.
Um projeto só está "pronto" quando todos os itens estiverem marcados.

**Projeto:** 8. Rotas e fretes  **Data de conclusão:** 04/12/2026

## 1. Funciona
- [x] O código roda do zero, numa pasta limpa, seguindo só o README
  - Testado num ambiente virtual novo, instalando só o `requirements.txt` (pandas 3.1, OR-Tools 9.15): dados gerados, rota calculada, planilha e mapa salvos em `saida/`
  - Também testado sem OR-Tools instalado (usa vizinho mais próximo + 2-opt) e com uma API de rotas compatível com OSRM simulada localmente
- [x] Testei um caso de erro (ex.: arquivo que não existe) e a mensagem é clara
  - Testado: arquivo ausente, coluna faltando, sem depósito, tabela de frete com texto, latitude impossível, longitude em branco, peso não numérico, peso acima da tabela e API de rotas fora do ar (volta para Haversine)

## 2. É seguro para mostrar
- [x] Todos os dados são **fictícios** (nada de empresa, cliente ou pessoa real)
  - Cidade, bairros e clientes inventados; coordenadas sorteadas com semente fixa; tabela de frete e custos inventados (explicado no README)
- [x] Não há senha, token ou e-mail pessoal no código
  - O endereço da API de rotas (opcional) só fica no `.env`, ignorado pelo Git; o repositório tem apenas o `.env.example`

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
  - Publicado em `portfolio-automacoes/08-rotas-fretes/`
- [ ] Descrição curta e tópicos (tags) preenchidos no GitHub
- [ ] Link adicionado à lista de projetos do portfólio / LinkedIn
