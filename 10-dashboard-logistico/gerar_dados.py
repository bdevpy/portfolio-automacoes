# =============================================================================
# gerar_dados.py
# -----------------------------------------------------------------------------
# O QUE ESTE ARQUIVO FAZ?
# Cria o arquivo dados/entregas.csv: o HISTÓRICO DE ENTREGAS de uma
# distribuidora fictícia que fica em São Paulo e manda mercadorias para
# 8 capitais, usando 4 transportadoras, de setembro a novembro de 2026.
#
# Cada linha é UMA entrega (um envio), com:
#   codigo         -> identificação da entrega (ex.: ENT-0001)
#   data_envio     -> dia em que a carga saiu do depósito
#   prazo_dias     -> quantos dias a transportadora prometeu levar
#   data_entrega   -> dia em que o cliente recebeu (VAZIO = ainda em trânsito)
#   transportadora -> quem levou
#   origem/destino -> de onde saiu e para onde foi (a ROTA)
#   peso_kg        -> peso da carga
#   valor_frete    -> quanto a empresa pagou pelo transporte (R$)
#
# ANALOGIA: é o "caderninho" que o setor de expedição preenche a cada
# caminhão que sai. Sozinho, o caderno é só uma lista enorme. O dashboard
# (painel) transforma essa lista em poucos números e gráficos que respondem:
# "estamos entregando no prazo?", "quem atrasa mais?", "qual rota custa mais?".
#
# IMPORTANTE: tudo é INVENTADO (empresa, transportadoras, códigos e valores).
# A "semente" fixa (random.seed) faz o sorteio sair SEMPRE IGUAL: quem rodar
# este arquivo em qualquer computador recebe exatamente os mesmos dados.
#
# Algumas linhas têm PROBLEMAS DE PROPÓSITO, para mostrar como o painel reage
# a dados ruins (que na vida real SEMPRE aparecem):
#   - ENT-0031 aparece DUAS VEZES (alguém lançou a mesma entrega de novo);
#   - ENT-0058 tem a data de entrega "31/11/2026" (novembro só tem 30 dias);
#   - ENT-0097 tem valor de frete NEGATIVO (erro de digitação);
#   - ENT-0142 foi "entregue" ANTES de ser enviada (datas trocadas);
#   - ENT-0175 está sem destino (cadastro incompleto).
#
# COMO RODAR:
#   python gerar_dados.py
# =============================================================================

# csv -> escrever arquivos CSV (tabelas em texto, separadas por vírgula).
import csv

# random -> sortear números (datas, pesos, atrasos...).
import random

# date -> representa um dia do calendário; timedelta -> uma "quantidade de dias".
from datetime import date, timedelta

# Path -> lidar com caminhos de pastas e arquivos em qualquer sistema.
from pathlib import Path


# -----------------------------------------------------------------------------
# CONFIGURAÇÕES
# -----------------------------------------------------------------------------
PASTA_PROJETO = Path(__file__).parent
PASTA_DADOS = PASTA_PROJETO / "dados"
ARQUIVO_ENTREGAS = PASTA_DADOS / "entregas.csv"

# Semente fixa: o "embaralhamento" sai sempre igual.
random.seed(2026)

TOTAL_ENTREGAS = 240
PRIMEIRO_DIA = date(2026, 9, 1)
ULTIMO_DIA = date(2026, 11, 30)
ORIGEM = "São Paulo/SP"

# Rotas: destino -> (prazo prometido em dias, valor fixo R$, valor por kg R$).
# Quanto mais longe, maior o prazo e mais caro o quilo.
ROTAS = {
    "Rio de Janeiro/RJ": (2, 180.0, 1.10),
    "Belo Horizonte/MG": (2, 190.0, 1.20),
    "Curitiba/PR":       (2, 170.0, 1.15),
    "Porto Alegre/RS":   (4, 260.0, 1.80),
    "Brasília/DF":       (3, 240.0, 1.70),
    "Goiânia/GO":        (3, 230.0, 1.65),
    "Salvador/BA":       (5, 320.0, 2.40),
    "Recife/PE":         (6, 360.0, 2.80),
}

# Transportadoras inventadas: nome -> (chance de atrasar, preço relativo).
# Ex.: 0.28 = atrasa em 28% das entregas; 0.92 = cobra 8% menos que a média.
TRANSPORTADORAS = {
    "TransRápido Cargas":   (0.06, 1.12),   # cara, mas pontual
    "Via Sul Logística":    (0.12, 1.00),
    "Expresso Horizonte":   (0.18, 0.95),
    "Norte Leve Transportes": (0.30, 0.88), # barata, mas atrasa muito
}


def formatar(dia):
    """Transforma uma data em texto no jeito brasileiro: 05/09/2026."""
    return dia.strftime("%d/%m/%Y")


def gerar_entregas():
    """Sorteia as entregas e devolve uma lista de linhas (listas de texto)."""
    linhas = []
    total_dias = (ULTIMO_DIA - PRIMEIRO_DIA).days

    for numero in range(1, TOTAL_ENTREGAS + 1):
        codigo = f"ENT-{numero:04d}"          # :04d -> número com 4 dígitos

        # Dia de envio sorteado dentro do período (randint = número inteiro).
        envio = PRIMEIRO_DIA + timedelta(days=random.randint(0, total_dias))
        destino = random.choice(list(ROTAS))
        transportadora = random.choice(list(TRANSPORTADORAS))
        prazo, valor_fixo, valor_kg = ROTAS[destino]
        chance_atraso, preco_relativo = TRANSPORTADORAS[transportadora]

        peso = round(random.uniform(20, 600), 1)
        frete = (valor_fixo + peso * valor_kg) * preco_relativo
        frete = round(frete * random.uniform(0.95, 1.05), 2)   # pequena variação

        # Quantos dias levou de verdade? Às vezes chega antes, às vezes atrasa.
        if random.random() < chance_atraso:
            dias_reais = prazo + random.choice([1, 1, 1, 2, 2, 3, 4, 6])
        else:
            dias_reais = prazo - random.choice([0, 0, 0, 1]) if prazo > 2 else prazo
        entrega = envio + timedelta(days=dias_reais)

        # Se a entrega "aconteceria" depois do fim do período, ela ainda está
        # na estrada: a data de entrega fica vazia (em trânsito).
        texto_entrega = formatar(entrega) if entrega <= ULTIMO_DIA else ""

        linhas.append([
            codigo, formatar(envio), prazo, texto_entrega, transportadora,
            ORIGEM, destino,
            # Peso e frete no formato brasileiro, com VÍRGULA decimal
            # (é assim que vem de um Excel em português).
            f"{peso:.1f}".replace(".", ","), f"{frete:.2f}".replace(".", ","),
        ])

    # Ordena pelo dia de envio (como num caderno de verdade).
    # A data está como texto "dd/mm/aaaa", então invertemos para aaaa-mm-dd.
    linhas.sort(key=lambda linha: linha[1][6:] + linha[1][3:5] + linha[1][:2])
    # Renumera os códigos na ordem de envio (ENT-0001 é o primeiro a sair).
    for numero, linha in enumerate(linhas, start=1):
        linha[0] = f"ENT-{numero:04d}"
    return linhas


def colocar_problemas(linhas):
    """Estraga algumas linhas DE PROPÓSITO (veja a lista no topo do arquivo)."""
    # linhas[30] é a ENT-0031 (a lista começa no 0).
    # 1) Linha repetida: copia a ENT-0031 e coloca logo depois dela.
    linhas.insert(31, list(linhas[30]))

    # Depois do insert, os índices das linhas seguintes andaram 1 casa.
    def achar(codigo):
        return next(linha for linha in linhas if linha[0] == codigo)

    # 2) Data impossível (novembro tem 30 dias).
    achar("ENT-0058")[3] = "31/11/2026"
    # 3) Frete negativo.
    linha = achar("ENT-0097")
    linha[8] = "-" + linha[8]
    # 4) Entregue antes de enviar: coloca a entrega 3 dias ANTES do envio.
    linha = achar("ENT-0142")
    dia, mes, ano = map(int, linha[1].split("/"))
    linha[3] = formatar(date(ano, mes, dia) - timedelta(days=3))
    # 5) Destino em branco.
    achar("ENT-0175")[6] = ""
    return linhas


def main():
    PASTA_DADOS.mkdir(exist_ok=True)
    linhas = colocar_problemas(gerar_entregas())

    # newline="" evita linhas em branco extras no Windows.
    # encoding="utf-8-sig" faz o Excel abrir os acentos corretamente.
    with open(ARQUIVO_ENTREGAS, "w", newline="", encoding="utf-8-sig") as arquivo:
        escritor = csv.writer(arquivo)
        escritor.writerow(["codigo", "data_envio", "prazo_dias", "data_entrega",
                           "transportadora", "origem", "destino", "peso_kg", "valor_frete"])
        escritor.writerows(linhas)

    print(f"Criado: {ARQUIVO_ENTREGAS.relative_to(PASTA_PROJETO)} "
          f"({len(linhas)} linhas, 5 com problemas de propósito)")


# Só roda o main() quando o arquivo é executado diretamente
# (e não quando outro arquivo faz "import gerar_dados").
if __name__ == "__main__":
    main()
