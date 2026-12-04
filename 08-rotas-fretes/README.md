# 🗺️ Rotas e Fretes

Automação em Python que recebe a **lista de entregas do dia** (com as coordenadas de cada cliente), descobre a **ordem de visita que faz o veículo rodar menos**, compara com a ordem original e mostra a **economia em km, tempo e reais**. Também estima o **horário de chegada** em cada cliente, calcula o **frete** de cada entrega por peso e distância e gera uma **planilha** e um **mapa** com as duas rotas.

> Projeto 8 de 10 do meu portfólio de automações administrativas e logísticas.
> Todos os dados são **fictícios** e gerados por script.

> ⚠️ **O que é simulado:**
> - A cidade "Vila Aurora", os bairros e os clientes **não existem**. As coordenadas foram **sorteadas** numa área de uns 15 km e não correspondem a nenhum endereço ou cliente real.
> - A tabela de frete, o custo por km, a velocidade média e o tempo por parada são **valores inventados**, fáceis de ajustar no topo do script.
> - Por padrão, a distância é **estimada** pelas coordenadas (linha reta pela fórmula de Haversine × 1,3, porque o carro não anda em linha reta). Assim o projeto roda **sem internet e sem conta** em API nenhuma. Se quiser distâncias reais pelas ruas, dá para ligar uma API de rotas pelo `.env` (veja abaixo).

---

## 🧩 O problema

Uma distribuidora que faz 15 entregas por dia costuma montar a rota **na ordem em que os pedidos chegaram**, ou "de cabeça". O motorista cruza a cidade várias vezes, gasta combustível à toa e chega tarde nos últimos clientes. Além disso, o frete de cada cliente é calculado à mão numa tabela, com risco de erro.

## ⏱️ Antes e depois

| | Antes (ordem dos pedidos) | Depois (rota otimizada) |
|---|---|---|
| Distância rodada | 133,8 km | **60,0 km** (−55%) |
| Tempo na rua (dirigindo + paradas) | 7h13 | **4h16** (−2h57) |
| Custo do veículo (R$ 2,10/km) | R$ 281,01 | **R$ 125,91** |
| Economia no mês (22 dias úteis) | | **≈ R$ 3.412** e 1.625 km |
| Frete de cada cliente | Calculado à mão, um por um | Calculado sozinho, por faixa de peso + km |
| Endereço com coordenada errada | Motorista descobre na rua | Detectado antes de sair, com o motivo |

*(Números do exemplo fictício: 14 entregas válidas.)*

## ⚙️ Como funciona

1. **Lê** `dados/entregas.csv` (depósito + entregas, com latitude, longitude e peso) e `dados/tabela_frete.csv`.
2. **Confere cada linha**: latitude entre −90 e 90, longitude entre −180 e 180, peso maior que zero. Linhas com problema ficam **fora da rota** e vão para a aba *Problemas*.
3. **Monta a matriz de distâncias** (a distância de cada ponto para cada outro ponto), pela fórmula de Haversine ou por uma API de rotas.
4. **Procura a melhor ordem** em três etapas e fica com a mais curta:
   - **Vizinho mais próximo**: "de onde estou, vou para o cliente mais perto que falta";
   - **2-opt**: desfaz os "cruzamentos" da rota enquanto ela encurtar;
   - **OR-Tools** (biblioteca do Google para rotas), se estiver instalado.
5. **Calcula tempo, custo e frete**: horário de chegada em cada cliente, custo do veículo e frete = valor fixo da faixa de peso + valor por km do depósito até o cliente.
6. **Salva** a planilha `saida/rota_AAAA-MM-DD_HHMM.xlsx` e o mapa `saida/mapa_rota_AAAA-MM-DD_HHMM.png`.

### Mapa: antes e depois

![Rota original cheia de cruzamentos ao lado da rota otimizada](imagens/mapa_rota.png)

### Terminal

![Saída do script no terminal com a ordem de entrega e a economia](imagens/terminal.png)

### Planilha

Abas: **Rota otimizada**, **Comparação**, **Métodos testados**, **Problemas** e **Premissas**. A entrega com frete "sob consulta" (peso acima da tabela) fica em amarelo.

![Planilha com a ordem de entrega, fretes e a comparação](imagens/planilha.png)

### 🛡️ Erros tratados (com mensagem clara)

| Situação | O que o robô faz |
|---|---|
| Arquivo de entregas ou de frete não existe | Para e diz qual arquivo falta e como criá-lo |
| Falta uma coluna no CSV | Diz quais colunas faltam e quais são esperadas |
| Latitude ou longitude impossível (ex.: 123,4) | Tira a entrega da rota e explica o motivo |
| Coordenada ou peso em branco / com texto | Tira a entrega da rota e explica o motivo |
| Sem linha de depósito (`DEP`) | Para e explica que a rota precisa de um ponto de partida |
| Peso acima da maior faixa da tabela | Mantém na rota, mas marca o frete como "sob consulta" |
| Carga acima da capacidade do veículo | Avisa que será preciso dividir em duas viagens |
| API de rotas fora do ar | Avisa e usa o cálculo por coordenadas no lugar |
| Planilha aberta no Excel | Pede para fechar e rodar de novo |
| OR-Tools não instalado | Segue só com vizinho mais próximo + 2-opt |

Números com vírgula (`-23,55`) ou ponto (`-23.55`) são aceitos.

## 📁 Estrutura

```
08-rotas-fretes/
├── calcular_rotas.py      # script principal (rota, economia, frete, planilha e mapa)
├── gerar_dados.py         # cria os CSVs de exemplo (fictícios, sempre iguais)
├── dados/
│   ├── entregas.csv       # depósito + 16 entregas (3 com problemas de propósito)
│   └── tabela_frete.csv   # faixas de peso: valor fixo + valor por km
├── saida/                 # planilhas e mapas gerados (fora do Git)
├── imagens/               # prints usados neste README
├── .env.example           # modelo para usar uma API de rotas real (opcional)
├── requirements.txt
└── CHECKLIST.md
```

## ▶️ Como rodar

Pré-requisito: **Python 3.10 ou mais novo**.

```bash
# 1. Entre na pasta do projeto
cd 08-rotas-fretes

# 2. Instale as bibliotecas
pip install -r requirements.txt

# 3. (Opcional) Recrie os dados de exemplo
python gerar_dados.py

# 4. Calcule a rota!
python calcular_rotas.py
```

Depois, abra a planilha e o mapa que aparecem na pasta `saida/`.

**Usando a sua própria lista:** monte um CSV com as colunas `codigo, cliente, bairro, latitude, longitude, peso_kg` (uma linha com `codigo = DEP` para o depósito) e rode `python calcular_rotas.py --arquivo minha_lista.csv`. Para pegar a coordenada de um endereço, clique no lugar no Google Maps: os dois números que aparecem são latitude e longitude.

**Para testar um erro:** `python calcular_rotas.py --arquivo nao_existe.csv`.

### Usando distâncias reais pelas ruas (opcional)

1. Copie `.env.example` para `.env`.
2. Preencha `ROTAS_API_URL` com o endereço de um servidor compatível com **OSRM** (roteador de código aberto). Pode ser um servidor seu ou o de demonstração do projeto OSRM, que tem limite de uso.
3. Rode de novo. Se a API falhar, o robô avisa e volta sozinho para o cálculo por coordenadas.

APIs pagas (Google Maps, Mapbox...) usam outro formato e pedem chave: guarde a chave **só no `.env`** (que está no `.gitignore`) e adapte a função `matriz_api()`.

## 🛠️ Tecnologias

- **pandas**: ler os CSVs e montar as tabelas de resultado
- **openpyxl**: cores, formato de dinheiro e cabeçalho congelado na planilha
- **matplotlib**: desenhar o mapa com as duas rotas lado a lado
- **OR-Tools** (Google): otimização de rotas (opcional)
- **math** (biblioteca padrão): fórmula de Haversine
- **requests** + **python-dotenv**: API de rotas opcional, configurada pelo `.env`

## 💡 O que aprendi

- Calcular distância entre coordenadas com a **fórmula de Haversine** (a Terra é redonda!)
- Montar uma **matriz de distâncias** e representar uma rota como uma lista de pontos
- Implementar duas heurísticas clássicas do **Problema do Caixeiro-Viajante**: vizinho mais próximo e **2-opt**
- Usar o **OR-Tools** e comparar o resultado com o meu próprio algoritmo
- Traduzir km em **tempo e dinheiro** para mostrar o valor da automação
- Validar dados de entrada e separar o que dá para aproveitar do que precisa de correção
- Deixar uma API externa como **bônus opcional**, com plano B quando ela falha

## 🚀 Próximos passos

- Dividir as entregas entre **vários veículos** respeitando a capacidade de cada um (o OR-Tools já suporta)
- Respeitar **janelas de horário** dos clientes (ex.: "só recebe de manhã")
- Mostrar a rota num mapa interativo com ruas (biblioteca `folium`)
- Levar km rodados e custos para o painel do Projeto 10 (dashboard logístico)
