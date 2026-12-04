# =============================================================================
# gerar_dados.py
# -----------------------------------------------------------------------------
# O QUE ESTE ARQUIVO FAZ?
# Cria os DADOS DE MENTIRA do projeto, em dois arquivos CSV:
#   1. dados/entregas.csv     -> o DEPÓSITO (de onde o caminhão sai) e os
#                                PONTOS DE ENTREGA do dia, cada um com
#                                latitude, longitude e peso da carga;
#   2. dados/tabela_frete.csv -> quanto a empresa COBRA de frete, por faixa
#                                de peso (valor fixo + valor por km).
#
# ANALOGIA: é a folha que o motorista recebe de manhã ("hoje você leva estas
# caixas para estes endereços") e a tabela de preços pendurada no balcão.
#
# O QUE É LATITUDE E LONGITUDE?
# São o "endereço" de um ponto no planeta, em números:
#   - latitude  = quanto ao norte ou ao sul da linha do Equador (-90 a 90);
#   - longitude = quanto a leste ou a oeste de Greenwich, na Inglaterra
#                 (-180 a 180).
# É o mesmo par de números que aparece quando você toca num lugar do mapa
# do celular.
#
# IMPORTANTE: tudo é INVENTADO. A cidade "Vila Aurora", os bairros e os
# clientes não existem. As coordenadas foram SORTEADAS numa área de uns
# 15 km; não correspondem a nenhum cliente ou endereço real.
#
# Duas linhas têm ERROS DE PROPÓSITO (uma latitude impossível e uma
# longitude vazia) para mostrar como o robô reage a dados ruins.
#
# COMO RODAR:
#   python gerar_dados.py
# =============================================================================

# csv -> escrever arquivos CSV (tabelas em texto, separadas por vírgula).
import csv

# random -> sortear números (as coordenadas e os pesos).
import random

# Path -> lidar com caminhos de pastas e arquivos em qualquer sistema.
from pathlib import Path


# -----------------------------------------------------------------------------
# CONFIGURAÇÕES
# -----------------------------------------------------------------------------
PASTA_PROJETO = Path(__file__).parent
PASTA_DADOS = PASTA_PROJETO / "dados"
ARQUIVO_ENTREGAS = PASTA_DADOS / "entregas.csv"
ARQUIVO_FRETE = PASTA_DADOS / "tabela_frete.csv"

# SEMENTE do sorteio: com o mesmo número, o "sorteio" dá SEMPRE o mesmo
# resultado. Assim, quem baixar o projeto vê exatamente os mesmos dados.
random.seed(8)

# O centro da nossa cidade de mentira e o "raio" do sorteio, em graus.
# 0,06 grau é mais ou menos 6,5 km.
CENTRO_LAT = -23.5500
CENTRO_LON = -46.6300
ESPALHAMENTO = 0.06

# O depósito fica num canto da cidade (como costuma ser na vida real:
# galpões ficam perto das saídas, não no centro).
DEPOSITO = ("DEP", "Depósito Vila Aurora", "Distrito Industrial", -23.5950, -46.6900, 0)

# Clientes e bairros inventados. A ORDEM desta lista é a ordem em que os
# pedidos chegaram, e é a ordem "original" (sem otimizar) da rota.
CLIENTES = [
    ("Padaria Pão Dourado",       "Jardim das Flores"),
    ("Mercadinho Boa Compra",     "Vila Nova Aurora"),
    ("Farmácia Bem Estar",        "Centro"),
    ("Papelaria Ponto Azul",      "Alto da Colina"),
    ("Pet Shop Patas Felizes",    "Parque dos Ipês"),
    ("Restaurante Sabor Caseiro", "Jardim das Flores"),
    ("Loja Casa & Cia",           "Vila Esperança"),
    ("Academia Corpo em Forma",   "Centro"),
    ("Floricultura Primavera",    "Parque dos Ipês"),
    ("Ótica Visão Clara",         "Alto da Colina"),
    ("Hortifrúti Verde Vale",     "Vila Esperança"),
    ("Livraria Página Nova",      "Vila Nova Aurora"),
    ("Bazar Tudo Aqui",           "Recanto Verde"),
    ("Clínica Sorriso Leve",      "Recanto Verde"),
    ("Oficina Motor Forte",       "Jardim Primavera"),
    ("Cafeteria Grão Nobre",      "Jardim Primavera"),
]

# Tabela de frete fictícia: (peso máximo da faixa em kg, valor fixo em R$,
# valor por km em R$). Ex.: uma caixa de 8 kg cai na faixa "até 15 kg".
TABELA_FRETE = [
    (5,  12.00, 1.20),
    (15, 18.00, 1.50),
    (30, 25.00, 1.90),
    (50, 35.00, 2.40),
]


def gerar_entregas():
    """Monta a lista de linhas do entregas.csv (depósito + entregas)."""
    linhas = [DEPOSITO]

    for numero, (cliente, bairro) in enumerate(CLIENTES, start=1):
        # Código da entrega: E01, E02... (:02d = número com 2 dígitos)
        codigo = f"E{numero:02d}"

        # uniform(a, b) sorteia um número com vírgula entre a e b.
        lat = round(CENTRO_LAT + random.uniform(-ESPALHAMENTO, ESPALHAMENTO), 5)
        lon = round(CENTRO_LON + random.uniform(-ESPALHAMENTO, ESPALHAMENTO), 5)

        # Peso da carga: entre 1 e 45 kg, com 1 casa decimal.
        peso = round(random.uniform(1, 45), 1)

        linhas.append((codigo, cliente, bairro, lat, lon, peso))

    # --- ERROS DE PROPÓSITO (para testar o tratamento de erros) ---
    # E05: latitude 123 é impossível (o máximo é 90): alguém digitou errado.
    codigo, cliente, bairro, _, lon, peso = linhas[5]
    linhas[5] = (codigo, cliente, bairro, 123.4567, lon, peso)

    # E12: longitude em branco (o cadastro do cliente ficou incompleto).
    codigo, cliente, bairro, lat, _, peso = linhas[12]
    linhas[12] = (codigo, cliente, bairro, lat, "", peso)

    # E09: carga de 62 kg, acima da maior faixa da tabela (50 kg).
    # Ela ENTRA na rota, mas o frete fica "sob consulta".
    codigo, cliente, bairro, lat, lon, _ = linhas[9]
    linhas[9] = (codigo, cliente, bairro, lat, lon, 62.0)

    return linhas


def main():
    # Cria a pasta dados/ se ela ainda não existir.
    PASTA_DADOS.mkdir(exist_ok=True)

    # newline="" evita linhas em branco extras no Windows.
    # encoding="utf-8-sig" faz o Excel abrir os acentos corretamente.
    with open(ARQUIVO_ENTREGAS, "w", newline="", encoding="utf-8-sig") as arquivo:
        escritor = csv.writer(arquivo)
        escritor.writerow(["codigo", "cliente", "bairro", "latitude", "longitude", "peso_kg"])
        escritor.writerows(gerar_entregas())

    with open(ARQUIVO_FRETE, "w", newline="", encoding="utf-8-sig") as arquivo:
        escritor = csv.writer(arquivo)
        escritor.writerow(["peso_ate_kg", "valor_fixo", "valor_por_km"])
        escritor.writerows(TABELA_FRETE)

    print(f"Criado: {ARQUIVO_ENTREGAS.relative_to(PASTA_PROJETO)} "
          f"(1 depósito + {len(CLIENTES)} entregas, 3 com problemas de propósito)")
    print(f"Criado: {ARQUIVO_FRETE.relative_to(PASTA_PROJETO)} ({len(TABELA_FRETE)} faixas de peso)")


# Só roda o main() quando o arquivo é executado diretamente
# (e não quando outro arquivo faz "import gerar_dados").
if __name__ == "__main__":
    main()
