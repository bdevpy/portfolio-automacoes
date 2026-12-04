# =============================================================================
# calcular_rotas.py
# -----------------------------------------------------------------------------
# O QUE ESTE ARQUIVO FAZ?
# Lê a lista de entregas do dia e descobre em que ORDEM o veículo deve passar
# pelos clientes para RODAR MENOS. Depois:
#   - compara com a ordem original (a ordem em que os pedidos chegaram) e
#     mostra a ECONOMIA em km, minutos e reais;
#   - estima o horário de chegada em cada cliente;
#   - calcula o FRETE de cada entrega (por peso e distância);
#   - salva tudo numa PLANILHA e desenha um MAPA das duas rotas.
#
# ANALOGIA: pense num carteiro com 14 cartas. Se ele entregar na ordem em que
# as cartas chegaram, vai e volta pela cidade inteira. Se antes ele organizar
# as cartas pelo caminho ("esta rua, depois a vizinha..."), anda bem menos.
# Este robô é o carteiro organizando as cartas antes de sair.
#
# COMO O ROBÔ ESCOLHE A ORDEM? Em 3 etapas, da mais simples à mais esperta:
#   1. VIZINHO MAIS PRÓXIMO: "de onde estou, vou para o cliente mais perto
#      que ainda não visitei". Simples e rápido, mas às vezes erra feio.
#   2. 2-OPT: pega a rota pronta e procura "cruzamentos" (trechos que se
#      cruzam como um X). Desfaz cada cruzamento e vê se ficou mais curto.
#   3. OR-TOOLS (se estiver instalado): biblioteca gratuita do Google feita
#      para problemas de rota. Testa muitas combinações em 2 segundos.
#   No fim, o robô fica com a MELHOR das rotas encontradas.
#
# DE ONDE VEM A DISTÂNCIA?
# Por padrão, do cálculo "em linha reta" entre duas coordenadas (fórmula de
# Haversine), multiplicado por um fator de ruas (1,3), porque o carro não
# anda em linha reta. Não precisa de internet nem de conta nenhuma.
# Opcionalmente, dá para usar uma API de rotas de verdade (veja .env.example).
#
# COMO USAR (digite no terminal, dentro da pasta do projeto):
#   python calcular_rotas.py                          -> usa dados/entregas.csv
#   python calcular_rotas.py --arquivo outro.csv      -> usa outra lista
# =============================================================================

# --- Ferramentas da biblioteca padrão (já vêm com o Python) ---

# argparse -> ler opções digitadas no terminal (como --arquivo).
import argparse

# math -> funções de matemática (seno, cosseno, raiz quadrada...).
import math

# os -> ler "variáveis de ambiente": configurações guardadas FORA do código.
import os

# sys -> encerrar o programa com código de erro (sys.exit).
import sys

# datetime, timedelta -> horários ("saída 08:00 + 25 minutos = 08:25").
from datetime import date, datetime, timedelta

# Path -> lidar com caminhos de pastas e arquivos em qualquer sistema.
from pathlib import Path

# --- Bibliotecas externas (instaladas pelo requirements.txt) ---

# pandas -> ler o CSV como uma TABELA e salvar a planilha Excel.
import pandas as pd

# Ferramentas do openpyxl para deixar a planilha bonita.
from openpyxl.styles import Alignment, Font, PatternFill

# matplotlib -> desenhar gráficos. "Agg" = desenhar direto num arquivo de
# imagem, sem abrir janela (funciona até em servidor sem tela).
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

# OR-Tools é OPCIONAL: se não estiver instalado, o robô usa só as etapas 1 e 2.
# try/except = "tente importar; se der erro, siga sem ele".
try:
    from ortools.constraint_solver import pywrapcp, routing_enums_pb2
    ORTOOLS_DISPONIVEL = True
except ImportError:
    ORTOOLS_DISPONIVEL = False

# load_dotenv -> lê o arquivo .env (só usado se você configurar uma API real).
try:
    from dotenv import load_dotenv
except ImportError:
    load_dotenv = None


# -----------------------------------------------------------------------------
# CONFIGURAÇÕES (os números da "operação" de mentira; ajuste à vontade)
# -----------------------------------------------------------------------------
PASTA_PROJETO = Path(__file__).parent
ARQUIVO_ENTREGAS = PASTA_PROJETO / "dados" / "entregas.csv"
ARQUIVO_FRETE = PASTA_PROJETO / "dados" / "tabela_frete.csv"
PASTA_SAIDA = PASTA_PROJETO / "saida"

RAIO_TERRA_KM = 6371          # raio médio da Terra, usado na fórmula de Haversine
FATOR_RUAS = 1.3              # ruas fazem curvas: 1 km em linha reta ≈ 1,3 km de carro
VELOCIDADE_MEDIA_KMH = 25     # velocidade média na cidade, com trânsito e semáforos
MINUTOS_POR_PARADA = 8        # tempo para estacionar, descarregar e pegar assinatura
CUSTO_POR_KM = 2.10           # quanto custa rodar 1 km (combustível + manutenção), em R$
HORA_SAIDA = "08:00"          # horário em que o veículo sai do depósito
CAPACIDADE_VEICULO_KG = 600   # quanto peso o veículo aguenta
DIAS_UTEIS_MES = 22           # para projetar a economia do mês
SEGUNDOS_ORTOOLS = 2          # quanto tempo o OR-Tools pode "pensar"

# Cores da planilha (código hexadecimal de cor, como no Excel).
COR_CABECALHO = "1F4E78"      # azul escuro
COR_ECONOMIA = "C6EFCE"       # verde claro
COR_ALERTA = "FFEB9C"         # amarelo


# =============================================================================
# ERRO "DO NEGÓCIO"
# =============================================================================
# Um tipo de erro nosso, para problemas que impedem o robô de trabalhar
# (arquivo ausente, coluna faltando...). A mensagem é escrita para o usuário.
class ErroDados(Exception):
    """Problema nos arquivos de entrada (a mensagem explica o que fazer)."""


# =============================================================================
# PASSO 1: LER E CONFERIR OS DADOS
# =============================================================================
def ler_csv(caminho, colunas_obrigatorias):
    """Lê um CSV e confere se as colunas necessárias existem."""
    caminho = Path(caminho)

    # Arquivo não existe? Explicamos o que fazer, em vez de um erro feio.
    if not caminho.exists():
        raise ErroDados(
            f"Arquivo não encontrado: {caminho}\n"
            "   Rode primeiro: python gerar_dados.py"
        )

    # dtype=str -> lê TUDO como texto. Assim, nós mesmos conferimos cada
    # número (e damos uma mensagem clara quando alguém digitou "abc").
    # keep_default_na=False -> célula vazia vira "" (texto vazio), e não NaN.
    tabela = pd.read_csv(caminho, dtype=str, keep_default_na=False, encoding="utf-8-sig")

    # Conjuntos (set) permitem fazer "o que falta?" com uma subtração.
    faltando = set(colunas_obrigatorias) - set(tabela.columns)
    if faltando:
        raise ErroDados(
            f"O arquivo {caminho.name} não tem as colunas: {', '.join(sorted(faltando))}\n"
            f"   Colunas esperadas: {', '.join(colunas_obrigatorias)}"
        )
    return tabela


def converter_numero(texto):
    """Transforma texto em número. Aceita vírgula ou ponto ("12,5" ou "12.5").
    Devolve None se não for um número."""
    texto = str(texto).strip().replace(",", ".")
    if texto == "":
        return None
    try:
        return float(texto)
    except ValueError:
        return None


def conferir_coordenada(latitude, longitude):
    """Devolve uma mensagem de erro, ou None se a coordenada estiver certa."""
    if latitude is None or longitude is None:
        return "coordenada em branco ou não numérica"
    # A latitude vai de -90 (polo sul) a 90 (polo norte).
    if not -90 <= latitude <= 90:
        return f"latitude {latitude} impossível (deve ficar entre -90 e 90)"
    # A longitude vai de -180 a 180.
    if not -180 <= longitude <= 180:
        return f"longitude {longitude} impossível (deve ficar entre -180 e 180)"
    return None


def ler_entregas(caminho):
    """Lê o depósito e as entregas. Linhas com problema vão para uma lista
    separada (e ficam FORA da rota), com o motivo explicado.

    Devolve: (lista de pontos válidos, lista de problemas).
    O ponto 0 da lista é SEMPRE o depósito.
    """
    colunas = ["codigo", "cliente", "bairro", "latitude", "longitude", "peso_kg"]
    tabela = ler_csv(caminho, colunas)

    pontos = []
    problemas = []
    deposito = None

    # iterrows() percorre a tabela linha por linha.
    for _, linha in tabela.iterrows():
        codigo = linha["codigo"].strip()
        latitude = converter_numero(linha["latitude"])
        longitude = converter_numero(linha["longitude"])
        peso = converter_numero(linha["peso_kg"])

        # Um dicionário guarda as informações de cada ponto com nomes claros.
        ponto = {
            "codigo": codigo,
            "cliente": linha["cliente"].strip(),
            "bairro": linha["bairro"].strip(),
            "latitude": latitude,
            "longitude": longitude,
            "peso_kg": peso,
        }

        erro = conferir_coordenada(latitude, longitude)
        if erro is None and codigo != "DEP" and (peso is None or peso <= 0):
            erro = "peso em branco, zero ou não numérico"

        if erro:
            problemas.append({"codigo": codigo, "cliente": ponto["cliente"], "problema": erro})
        elif codigo == "DEP":
            deposito = ponto
        else:
            pontos.append(ponto)

    # Sem depósito não há de onde sair: aí não dá para continuar.
    if deposito is None:
        raise ErroDados(
            f"O arquivo {Path(caminho).name} não tem um depósito válido.\n"
            "   A lista precisa de uma linha com codigo = DEP e coordenadas corretas."
        )
    if not pontos:
        raise ErroDados("Nenhuma entrega válida para montar a rota.")

    # O depósito entra na POSIÇÃO 0. As rotas sempre começam e terminam nele.
    return [deposito] + pontos, problemas


def ler_tabela_frete(caminho):
    """Lê as faixas de frete e devolve uma lista ordenada pelo peso."""
    tabela = ler_csv(caminho, ["peso_ate_kg", "valor_fixo", "valor_por_km"])
    faixas = []
    for numero, linha in enumerate(tabela.itertuples(), start=2):
        valores = [converter_numero(linha.peso_ate_kg),
                   converter_numero(linha.valor_fixo),
                   converter_numero(linha.valor_por_km)]
        if None in valores:
            raise ErroDados(f"Tabela de frete: a linha {numero} tem um valor que não é número.")
        faixas.append(tuple(valores))
    # sorted() ordena da faixa mais leve para a mais pesada.
    return sorted(faixas)


# =============================================================================
# PASSO 2: DISTÂNCIAS ENTRE TODOS OS PONTOS
# =============================================================================
def haversine_km(lat1, lon1, lat2, lon2):
    """Distância em LINHA RETA entre duas coordenadas, em km.

    A Terra é redonda, então não dá para usar a régua (Pitágoras) direto nas
    coordenadas. A fórmula de Haversine calcula o caminho "por cima da bola",
    como um avião voando de um ponto ao outro.
    """
    # As funções seno/cosseno do Python trabalham em RADIANOS, não em graus.
    lat1, lon1, lat2, lon2 = map(math.radians, (lat1, lon1, lat2, lon2))
    diferenca_lat = lat2 - lat1
    diferenca_lon = lon2 - lon1

    # A fórmula em si (não precisa decorar; está em qualquer livro de geografia).
    a = (math.sin(diferenca_lat / 2) ** 2
         + math.cos(lat1) * math.cos(lat2) * math.sin(diferenca_lon / 2) ** 2)
    return 2 * RAIO_TERRA_KM * math.asin(math.sqrt(a))


def matriz_haversine(pontos):
    """Monta a MATRIZ DE DISTÂNCIAS: uma tabela com a distância de cada ponto
    para cada outro ponto.

    ANALOGIA: é aquela tabela que existe no fim dos guias rodoviários, em que
    você cruza a linha "São Paulo" com a coluna "Campinas" e lê os km.
    matriz[i][j] = km para ir do ponto i ao ponto j.
    """
    matriz = []
    for origem in pontos:
        linha = []
        for destino in pontos:
            reta = haversine_km(origem["latitude"], origem["longitude"],
                                destino["latitude"], destino["longitude"])
            # Multiplicamos pelo fator de ruas: o carro faz curvas.
            linha.append(reta * FATOR_RUAS)
        matriz.append(linha)
    return matriz


def matriz_api(pontos, url_base, timeout):
    """OPCIONAL: pede as distâncias REAIS (pelas ruas) a uma API de rotas.

    Funciona com qualquer servidor compatível com OSRM (um roteador de código
    aberto). Se der qualquer problema, devolve None e o robô volta para o
    cálculo por coordenadas. Ou seja: a API é um "bônus", nunca uma dependência.
    """
    import requests  # só importamos se a API for usada

    # O OSRM espera as coordenadas como "longitude,latitude;longitude,latitude..."
    coordenadas = ";".join(f"{p['longitude']},{p['latitude']}" for p in pontos)
    endereco = f"{url_base.rstrip('/')}/table/v1/driving/{coordenadas}"
    try:
        resposta = requests.get(endereco, params={"annotations": "distance"}, timeout=timeout)
        resposta.raise_for_status()           # erro se a resposta não for 200 (OK)
        dados = resposta.json()
        # A API responde em METROS; dividimos por 1000 para ter km.
        return [[metros / 1000 for metros in linha] for linha in dados["distances"]]
    except (requests.RequestException, KeyError, TypeError, ValueError) as erro:
        print(f"   ⚠️  API de rotas não respondeu direito ({type(erro).__name__}).")
        print("       Usando o cálculo por coordenadas (Haversine) no lugar.")
        return None


def montar_matriz(pontos):
    """Escolhe de onde vêm as distâncias: API real (se configurada) ou Haversine."""
    if load_dotenv:
        load_dotenv(PASTA_PROJETO / ".env")
    url_api = os.getenv("ROTAS_API_URL", "").strip()

    if url_api:
        print(f"Distâncias: pedindo à API de rotas ({url_api})...")
        timeout = converter_numero(os.getenv("ROTAS_TIMEOUT", "10")) or 10
        matriz = matriz_api(pontos, url_api, timeout)
        if matriz is not None:
            return matriz, "API de rotas (distância real pelas ruas)"

    return matriz_haversine(pontos), f"Haversine × {numero_br(FATOR_RUAS)} (estimativa sem internet)"


# =============================================================================
# PASSO 3: ENCONTRAR UMA BOA ORDEM DE ENTREGA
# =============================================================================
# Uma ROTA aqui é uma lista de números (as posições dos pontos), sempre
# começando e terminando no depósito (0). Exemplo: [0, 3, 1, 2, 0].
def distancia_rota(rota, matriz):
    """Soma os km de todos os trechos da rota."""
    # zip(rota, rota[1:]) forma os pares (0,3), (3,1), (1,2), (2,0).
    return sum(matriz[de][para] for de, para in zip(rota, rota[1:]))


def rota_original(quantidade):
    """A ordem em que os pedidos chegaram: 1, 2, 3... (sem otimizar)."""
    return [0] + list(range(1, quantidade)) + [0]


def vizinho_mais_proximo(matriz):
    """ETAPA 1: sempre ir para o cliente mais perto que ainda falta visitar."""
    faltam = set(range(1, len(matriz)))   # todos menos o depósito
    rota = [0]                            # começamos no depósito
    while faltam:
        atual = rota[-1]                  # onde o veículo está agora
        # min(..., key=...) -> o cliente com a MENOR distância a partir daqui.
        proximo = min(faltam, key=lambda cliente: matriz[atual][cliente])
        rota.append(proximo)
        faltam.remove(proximo)
    rota.append(0)                        # volta para o depósito
    return rota


def melhorar_2opt(rota, matriz):
    """ETAPA 2: desfazer "cruzamentos" enquanto isso encurtar a rota.

    COMO FUNCIONA: escolhemos um trecho do meio da rota e o INVERTEMOS.
    Ex.: [0, 1, 4, 3, 2, 5, 0] -> invertendo [4, 3, 2] -> [0, 1, 2, 3, 4, 5, 0].
    Se a rota ficou mais curta, guardamos. Repetimos até não melhorar mais.
    """
    melhor = rota[:]                      # [:] = fazer uma CÓPIA da lista
    melhorou = True
    while melhorou:
        melhorou = False
        # i e j marcam o começo e o fim do trecho a inverter
        # (nunca mexemos no depósito do começo nem do fim).
        for i in range(1, len(melhor) - 2):
            for j in range(i + 1, len(melhor) - 1):
                # [::-1] = a mesma lista de trás para frente.
                candidata = melhor[:i] + melhor[i:j + 1][::-1] + melhor[j + 1:]
                if distancia_rota(candidata, matriz) < distancia_rota(melhor, matriz) - 1e-9:
                    melhor = candidata
                    melhorou = True
    return melhor


def rota_ortools(matriz):
    """ETAPA 3 (opcional): pedir ao OR-Tools a melhor rota que ele achar.

    O OR-Tools trabalha com números INTEIROS, então convertemos km em metros.
    """
    quantidade = len(matriz)
    metros = [[round(km * 1000) for km in linha] for linha in matriz]

    # O "gerente" traduz entre os nossos números de ponto e os números
    # internos do OR-Tools. 1 = um veículo; 0 = o depósito.
    gerente = pywrapcp.RoutingIndexManager(quantidade, 1, 0)
    modelo = pywrapcp.RoutingModel(gerente)

    # Ensinamos ao OR-Tools quanto "custa" ir de um ponto a outro.
    def custo(indice_de, indice_para):
        return metros[gerente.IndexToNode(indice_de)][gerente.IndexToNode(indice_para)]

    id_custo = modelo.RegisterTransitCallback(custo)
    modelo.SetArcCostEvaluatorOfAllVehicles(id_custo)

    # Estratégia: começar pelo "arco mais barato" e depois refinar com uma
    # busca local guiada, por no máximo SEGUNDOS_ORTOOLS segundos.
    parametros = pywrapcp.DefaultRoutingSearchParameters()
    parametros.first_solution_strategy = routing_enums_pb2.FirstSolutionStrategy.PATH_CHEAPEST_ARC
    parametros.local_search_metaheuristic = (
        routing_enums_pb2.LocalSearchMetaheuristic.GUIDED_LOCAL_SEARCH)
    parametros.time_limit.FromSeconds(SEGUNDOS_ORTOOLS)

    solucao = modelo.SolveWithParameters(parametros)
    if solucao is None:
        return None

    # Percorremos a solução do começo ao fim, anotando cada ponto.
    rota = []
    indice = modelo.Start(0)
    while not modelo.IsEnd(indice):
        rota.append(gerente.IndexToNode(indice))
        indice = solucao.Value(modelo.NextVar(indice))
    rota.append(0)
    return rota


def otimizar(matriz):
    """Roda as etapas e devolve um dicionário {nome do método: rota}."""
    rotas = {}
    rotas["Vizinho mais próximo"] = vizinho_mais_proximo(matriz)
    rotas["Vizinho + 2-opt"] = melhorar_2opt(rotas["Vizinho mais próximo"], matriz)
    if ORTOOLS_DISPONIVEL:
        resultado = rota_ortools(matriz)
        if resultado:
            rotas["OR-Tools"] = resultado
    return rotas


# =============================================================================
# PASSO 4: TEMPO, CUSTO E FRETE
# =============================================================================
def minutos_dirigindo(km):
    """Quantos minutos para rodar tantos km na velocidade média."""
    return km / VELOCIDADE_MEDIA_KMH * 60


def resumo_rota(rota, matriz):
    """Km, tempo total (dirigindo + paradas) e custo de uma rota."""
    km = distancia_rota(rota, matriz)
    paradas = len(rota) - 2               # tira o depósito do começo e do fim
    minutos = minutos_dirigindo(km) + paradas * MINUTOS_POR_PARADA
    return {"km": km, "minutos": minutos, "custo": km * CUSTO_POR_KM}


def calcular_frete(peso, km, faixas):
    """Frete = valor fixo da faixa de peso + (valor por km × distância).

    Devolve (valor, faixa) ou (None, motivo) se o peso passar da tabela.
    """
    for peso_maximo, valor_fixo, valor_por_km in faixas:
        if peso <= peso_maximo:
            return round(valor_fixo + valor_por_km * km, 2), f"até {peso_maximo:g} kg"
    return None, f"acima de {faixas[-1][0]:g} kg: sob consulta"


def detalhar_rota(rota, pontos, matriz, faixas):
    """Monta a tabela da rota: ordem, chegada prevista, km e frete de cada parada."""
    horario = datetime.combine(date.today(), datetime.strptime(HORA_SAIDA, "%H:%M").time())
    km_acumulado = 0
    linhas = []

    for ordem, (de, para) in enumerate(zip(rota, rota[1:]), start=1):
        km_trecho = matriz[de][para]
        km_acumulado += km_trecho
        horario += timedelta(minutes=minutos_dirigindo(km_trecho))
        ponto = pontos[para]
        volta_deposito = para == 0

        if volta_deposito:
            frete, faixa = None, ""
        else:
            # O frete cobrado do cliente usa a distância DO DEPÓSITO ATÉ ELE,
            # e não a ordem da rota. Assim o preço é justo: não importa se ele
            # foi o 1º ou o 10º da fila.
            frete, faixa = calcular_frete(ponto["peso_kg"], matriz[0][para], faixas)

        linhas.append({
            "Ordem": "Volta" if volta_deposito else ordem,
            "Código": ponto["codigo"],
            "Cliente": ponto["cliente"],
            "Bairro": ponto["bairro"],
            "Chegada prevista": horario.strftime("%H:%M"),
            "Km do trecho": round(km_trecho, 2),
            "Km acumulado": round(km_acumulado, 2),
            "Peso (kg)": None if volta_deposito else ponto["peso_kg"],
            "Km do depósito": None if volta_deposito else round(matriz[0][para], 2),
            "Faixa de frete": faixa,
            "Frete (R$)": frete,
        })
        if not volta_deposito:
            horario += timedelta(minutes=MINUTOS_POR_PARADA)   # tempo descarregando

    return pd.DataFrame(linhas)


# =============================================================================
# PASSO 5: MOSTRAR E SALVAR OS RESULTADOS
# =============================================================================
def reais(valor):
    """Formata no padrão brasileiro: 1234.5 -> 'R$ 1.234,50'."""
    texto = f"{valor:,.2f}"                                   # '1,234.50'
    return "R$ " + texto.replace(",", "X").replace(".", ",").replace("X", ".")


def numero_br(valor, casas=1):
    """12.5 -> '12,5' (vírgula decimal, como usamos no Brasil)."""
    return f"{valor:.{casas}f}".replace(".", ",")


def horas(minutos):
    """135 -> '2h15'."""
    minutos = round(minutos)
    return f"{minutos // 60}h{minutos % 60:02d}"


def montar_comparacao(original, otimizada):
    """Tabela "antes x depois" com a economia do dia e do mês."""
    linhas = []
    for nome, chave, unidade in [("Distância", "km", "km"),
                                 ("Tempo total (dirigindo + paradas)", "minutos", "min"),
                                 ("Custo do veículo", "custo", "R$")]:
        economia = original[chave] - otimizada[chave]
        linhas.append({
            "Indicador": f"{nome} ({unidade})",
            "Ordem original": round(original[chave], 2),
            "Rota otimizada": round(otimizada[chave], 2),
            "Economia no dia": round(economia, 2),
            "Economia (%)": round(economia / original[chave] * 100, 1),
            f"Economia no mês ({DIAS_UTEIS_MES} dias)": round(economia * DIAS_UTEIS_MES, 2),
        })
    return pd.DataFrame(linhas)


def formatar_aba(aba, larguras_minimas=12):
    """Cabeçalho azul com letra branca, colunas na largura certa, topo congelado."""
    for celula in aba[1]:
        celula.font = Font(bold=True, color="FFFFFF")
        celula.fill = PatternFill("solid", fgColor=COR_CABECALHO)
        celula.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    for coluna in aba.columns:
        maior = max(len(str(c.value)) if c.value is not None else 0 for c in coluna)
        aba.column_dimensions[coluna[0].column_letter].width = max(larguras_minimas, min(maior + 2, 45))
    aba.freeze_panes = "A2"   # o cabeçalho fica parado ao rolar a planilha


def salvar_planilha(caminho, detalhe, comparacao, metodos, problemas, info):
    """Grava a planilha com 4 abas e aplica as cores."""
    abas = {
        "Rota otimizada": detalhe,
        "Comparação": comparacao,
        "Métodos testados": metodos,
        "Problemas": pd.DataFrame(problemas, columns=["codigo", "cliente", "problema"]),
        "Premissas": info,
    }
    try:
        with pd.ExcelWriter(caminho, engine="openpyxl") as escritor:
            for nome, tabela in abas.items():
                tabela.to_excel(escritor, sheet_name=nome, index=False)
                formatar_aba(escritor.sheets[nome])

            # Formato de dinheiro brasileiro na coluna de frete.
            aba = escritor.sheets["Rota otimizada"]
            coluna_frete = list(detalhe.columns).index("Frete (R$)") + 1
            # enumerate(..., start=2): a linha 1 do Excel é o cabeçalho.
            for numero_linha, (_, linha) in enumerate(detalhe.iterrows(), start=2):
                aba.cell(row=numero_linha, column=coluna_frete).number_format = '"R$" #,##0.00'
                # Frete "sob consulta" (vazio) fica amarelo, para chamar atenção.
                if linha["Ordem"] != "Volta" and pd.isna(linha["Frete (R$)"]):
                    for celula in aba[numero_linha]:
                        celula.fill = PatternFill("solid", fgColor=COR_ALERTA)

            # A coluna de economia fica verde.
            aba = escritor.sheets["Comparação"]
            for linha in aba.iter_rows(min_row=2, min_col=4, max_col=6):
                for celula in linha:
                    celula.fill = PatternFill("solid", fgColor=COR_ECONOMIA)
    except PermissionError:
        raise ErroDados(f"Não consegui salvar {caminho.name}. Ela está aberta no Excel? "
                        "Feche a planilha e rode de novo.")


def desenhar_mapa(caminho, pontos, original, otimizada, km_original, km_otimizada):
    """Desenha lado a lado a rota original e a otimizada.

    Não é um mapa com ruas (isso exigiria internet): é um gráfico em que o
    eixo X é a longitude e o eixo Y é a latitude. Dá para ver claramente
    o "vai e volta" da rota original e o caminho limpo da otimizada.
    """
    figura, (esquerda, direita) = plt.subplots(1, 2, figsize=(14, 6.5))

    for eixo, rota, titulo, cor in [
        (esquerda, original, f"Ordem original: {numero_br(km_original)} km", "#C0392B"),
        (direita, otimizada, f"Rota otimizada: {numero_br(km_otimizada)} km", "#1E8449"),
    ]:
        xs = [pontos[i]["longitude"] for i in rota]
        ys = [pontos[i]["latitude"] for i in rota]
        eixo.plot(xs, ys, "-", color=cor, linewidth=2, alpha=0.8, zorder=1)

        # Setinhas no meio de cada trecho, mostrando o sentido do percurso.
        for (x1, y1), (x2, y2) in zip(zip(xs, ys), zip(xs[1:], ys[1:])):
            eixo.annotate("", xy=((x1 + x2) / 2, (y1 + y2) / 2), xytext=(x1, y1),
                          arrowprops=dict(arrowstyle="->", color=cor, lw=1.6))

        # Clientes: bolinhas numeradas com a ordem de visita.
        for ordem, indice in enumerate(rota[1:-1], start=1):
            ponto = pontos[indice]
            eixo.scatter(ponto["longitude"], ponto["latitude"], s=320, color="white",
                         edgecolors=cor, linewidths=2, zorder=2)
            eixo.text(ponto["longitude"], ponto["latitude"], str(ordem), ha="center",
                      va="center", fontsize=9, fontweight="bold", zorder=3)

        # Depósito: quadrado preto.
        deposito = pontos[0]
        eixo.scatter(deposito["longitude"], deposito["latitude"], s=260, marker="s",
                     color="black", zorder=3)
        eixo.annotate("Depósito", (deposito["longitude"], deposito["latitude"]),
                      xytext=(8, -14), textcoords="offset points", fontsize=9)

        eixo.set_title(titulo, fontsize=13, fontweight="bold", color=cor)
        eixo.set_xlabel("Longitude")
        eixo.set_ylabel("Latitude")
        eixo.grid(alpha=0.3)
        eixo.set_aspect("equal", adjustable="datalim")

    economia = km_original - km_otimizada
    figura.suptitle(f"Entregas do dia: {len(pontos) - 1} clientes · economia de "
                    f"{numero_br(economia)} km ({numero_br(economia / km_original * 100)}%)",
                    fontsize=14)
    figura.tight_layout()
    figura.savefig(caminho, dpi=120)
    plt.close(figura)


# =============================================================================
# O PROGRAMA PRINCIPAL
# =============================================================================
def main():
    parser = argparse.ArgumentParser(description="Calcula a melhor ordem de entregas e o frete.")
    parser.add_argument("--arquivo", default=ARQUIVO_ENTREGAS, help="CSV com depósito e entregas")
    parser.add_argument("--frete", default=ARQUIVO_FRETE, help="CSV com a tabela de frete")
    argumentos = parser.parse_args()

    print("=" * 66)
    print("🚚  ROTAS E FRETES: planejamento das entregas do dia")
    print("=" * 66)

    # --- 1. Ler e conferir ---
    pontos, problemas = ler_entregas(argumentos.arquivo)
    faixas = ler_tabela_frete(argumentos.frete)
    entregas = pontos[1:]
    print(f"Entregas lidas: {len(entregas)} válidas, {len(problemas)} com problema")
    for problema in problemas:
        print(f"   ❌ {problema['codigo']} ({problema['cliente']}): {problema['problema']} "
              "-> fora da rota")

    peso_total = sum(p["peso_kg"] for p in entregas)
    if peso_total > CAPACIDADE_VEICULO_KG:
        print(f"   ⚠️  Carga de {numero_br(peso_total)} kg passa da capacidade do veículo "
              f"({CAPACIDADE_VEICULO_KG} kg). Será preciso dividir em duas viagens.")

    # --- 2. Distâncias ---
    matriz, origem_distancias = montar_matriz(pontos)
    print(f"Distâncias: {origem_distancias}")

    # --- 3. Rotas ---
    original = rota_original(len(pontos))
    candidatas = otimizar(matriz)
    if not ORTOOLS_DISPONIVEL:
        print("   (OR-Tools não instalado: usando vizinho mais próximo + 2-opt)")

    print("\nMétodos testados:")
    km_original = distancia_rota(original, matriz)
    print(f"   {'Ordem original':<22} {numero_br(km_original):>7} km")
    for nome, rota in candidatas.items():
        print(f"   {nome:<22} {numero_br(distancia_rota(rota, matriz)):>7} km")

    # A melhor é a de MENOR distância. Em empate, vale a primeira (mais simples).
    metodo, melhor = min(candidatas.items(), key=lambda item: round(distancia_rota(item[1], matriz), 3))
    print(f"   ✅ Escolhida: {metodo}")

    # --- 4. Resumos e frete ---
    resumo_original = resumo_rota(original, matriz)
    resumo_otimizada = resumo_rota(melhor, matriz)
    detalhe = detalhar_rota(melhor, pontos, matriz, faixas)

    print("\nOrdem de entrega:")
    for _, linha in detalhe.iterrows():
        if linha["Ordem"] == "Volta":
            rotulo, frete = "  ↩", ""
        else:
            rotulo = f"{linha['Ordem']:>3}"
            # pd.notna() = "tem valor?" (o frete sob consulta fica vazio).
            frete = reais(linha["Frete (R$)"]) if pd.notna(linha["Frete (R$)"]) else "frete sob consulta ⚠️"
        print(f"   {rotulo}. {linha['Chegada prevista']}  {linha['Código']:<4} {linha['Cliente']:<27} {frete}")

    economia_km = resumo_original["km"] - resumo_otimizada["km"]
    economia_min = resumo_original["minutos"] - resumo_otimizada["minutos"]
    economia_rs = resumo_original["custo"] - resumo_otimizada["custo"]
    print("\nAntes x depois:")
    print(f"   Ordem original: {numero_br(resumo_original['km']):>6} km · "
          f"{horas(resumo_original['minutos'])} · {reais(resumo_original['custo'])}")
    print(f"   Rota otimizada: {numero_br(resumo_otimizada['km']):>6} km · "
          f"{horas(resumo_otimizada['minutos'])} · {reais(resumo_otimizada['custo'])}")
    print(f"   💰 Economia: {numero_br(economia_km)} km "
          f"({numero_br(economia_km / resumo_original['km'] * 100)}%), "
          f"{round(economia_min)} min e {reais(economia_rs)} por dia "
          f"(≈ {reais(economia_rs * DIAS_UTEIS_MES)} por mês)")

    # Só as linhas de clientes (tira a volta ao depósito).
    clientes = detalhe[detalhe["Ordem"] != "Volta"]
    com_frete = clientes["Frete (R$)"].dropna()          # dropna() = tira os vazios
    sob_consulta = len(clientes) - len(com_frete)
    print(f"\nFrete a cobrar: {reais(com_frete.sum())} em {len(com_frete)} entregas"
          + (f" (+ {sob_consulta} sob consulta)" if sob_consulta else ""))

    # --- 5. Salvar ---
    PASTA_SAIDA.mkdir(exist_ok=True)
    carimbo = datetime.now().strftime("%Y-%m-%d_%H%M")
    arquivo_planilha = PASTA_SAIDA / f"rota_{carimbo}.xlsx"
    arquivo_mapa = PASTA_SAIDA / f"mapa_rota_{carimbo}.png"

    metodos = pd.DataFrame(
        [{"Método": "Ordem original", "Km": round(km_original, 2), "Escolhido": ""}]
        + [{"Método": nome, "Km": round(distancia_rota(rota, matriz), 2),
            "Escolhido": "✅" if nome == metodo else ""} for nome, rota in candidatas.items()]
    )
    premissas = pd.DataFrame([
        {"Premissa": "Origem das distâncias", "Valor": origem_distancias},
        {"Premissa": "Velocidade média (km/h)", "Valor": VELOCIDADE_MEDIA_KMH},
        {"Premissa": "Minutos por parada", "Valor": MINUTOS_POR_PARADA},
        {"Premissa": "Custo do veículo por km (R$)", "Valor": CUSTO_POR_KM},
        {"Premissa": "Saída do depósito", "Valor": HORA_SAIDA},
        {"Premissa": "Peso total da carga (kg)", "Valor": round(peso_total, 1)},
        {"Premissa": "Capacidade do veículo (kg)", "Valor": CAPACIDADE_VEICULO_KG},
        {"Premissa": "Dados", "Valor": "100% fictícios (gerados pelo gerar_dados.py)"},
    ])

    salvar_planilha(arquivo_planilha, detalhe,
                    montar_comparacao(resumo_original, resumo_otimizada),
                    metodos, problemas, premissas)
    desenhar_mapa(arquivo_mapa, pontos, original, melhor,
                  resumo_original["km"], resumo_otimizada["km"])

    print(f"\n📊 Planilha: {arquivo_planilha.relative_to(PASTA_PROJETO)}")
    print(f"🗺️  Mapa:     {arquivo_mapa.relative_to(PASTA_PROJETO)}")


if __name__ == "__main__":
    # Erros "esperados" viram uma mensagem amigável, sem aquele texto técnico
    # enorme (traceback) que assusta quem não é programador.
    try:
        main()
    except ErroDados as erro:
        print(f"\n❌ {erro}")
        sys.exit(1)
