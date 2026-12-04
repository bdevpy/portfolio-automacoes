# =============================================================================
# gerar_dados.py
# -----------------------------------------------------------------------------
# O QUE ESTE ARQUIVO FAZ?
# Monta o "MUNDO DE MENTIRA" do projeto, em dois arquivos:
#   1. dados/encomendas.xlsx -> a PLANILHA DE CONTROLE da empresa: uma linha
#      por encomenda enviada (código de rastreio, cliente, cidade, previsão...);
#   2. dados/api_simulada.json -> o "banco de dados" da TRANSPORTADORA DE
#      MENTIRA: o histórico de cada encomenda (postado, em trânsito, entregue).
#      Quem lê este arquivo é a api_simulada.py, não o nosso robô.
#
# ANALOGIA: é como montar um cenário de teatro. A planilha é o caderno do
# vendedor ("mandei estas encomendas"); o JSON é o que a transportadora sabe
# ("cada encomenda está em tal lugar"). O robô vai perguntar à transportadora
# e anotar as respostas no caderno.
#
# As DATAS são calculadas a partir de HOJE. Assim, em qualquer dia que você
# rodar, o cenário é o mesmo: sempre há encomendas no prazo, atrasadas e
# entregues. Rodar de novo apaga as anotações do robô e volta ao início.
#
# IMPORTANTE: códigos, clientes, cidades e transportadoras são INVENTADOS.
# O prefixo "TX" não pertence a nenhuma transportadora real.
#
# COMO RODAR:
#   python gerar_dados.py
# =============================================================================

# json -> salvar o histórico da transportadora num arquivo de texto
# organizado (o mesmo formato que as APIs de verdade usam para responder).
import json

# date, datetime, timedelta -> trabalhar com datas: "hoje", "hoje menos 3 dias"...
from datetime import date, datetime, timedelta

# Path -> lidar com caminhos de pastas e arquivos em qualquer sistema.
from pathlib import Path

# pandas -> montar a planilha como uma tabela e salvar em Excel.
import pandas as pd


# -----------------------------------------------------------------------------
# CONFIGURAÇÕES
# -----------------------------------------------------------------------------
PASTA_PROJETO = Path(__file__).parent
PASTA_DADOS = PASTA_PROJETO / "dados"
ARQUIVO_PLANILHA = PASTA_DADOS / "encomendas.xlsx"
ARQUIVO_API = PASTA_DADOS / "api_simulada.json"

HOJE = date.today()

# -----------------------------------------------------------------------------
# AS ENCOMENDAS (a planilha do vendedor)
# -----------------------------------------------------------------------------
# Cada linha: (código, pedido, cliente, cidade, transportadora,
#              dias desde o envio, prazo em dias, "roteiro" do que aconteceu)
#
# O "roteiro" diz o que a transportadora de mentira vai responder:
#   "entregue:N"   -> entregue N dias depois do envio
#   "transito:E"   -> ainda a caminho, com E etapas já cumpridas
#   "saiu"         -> saiu para entrega hoje
#   "invalido"     -> código digitado errado (formato não confere)
#   "inexistente"  -> código no formato certo, mas a transportadora não conhece
#   "lento"        -> a transportadora demora demais para responder (timeout)
#   "instavel"     -> a transportadora falha na 1ª tentativa e responde na 2ª
#
# Formato do código (padrão internacional de encomendas):
#   2 letras + 9 números + 2 letras. Exemplo: TX100000017BR
ENCOMENDAS = [
    ("TX100000017BR", "PED-2101", "Papelaria Aurora Ltda",      "Campinas/SP",       "Rota Sul Cargas",     9, 5, "entregue:4"),
    ("TX100000025BR", "PED-2102", "Mercadinho Bom Preço",       "Curitiba/PR",       "Rota Sul Cargas",     8, 6, "entregue:8"),
    ("TX100000033BR", "PED-2103", "Ótica Visão Clara",          "Belo Horizonte/MG", "LogVia Entregas",     6, 4, "entregue:3"),
    ("TX100000041BR", "PED-2104", "Pet Shop Amigo Fiel",        "Santos/SP",         "TransRápido Express", 5, 3, "entregue:2"),
    ("TX100000058BR", "PED-2105", "Farmácia Saúde Já",          "Salvador/BA",       "LogVia Entregas",     3, 7, "transito:2"),
    ("TX100000066BR", "PED-2106", "Floricultura Jardim Novo",   "Goiânia/GO",        "TransRápido Express", 2, 5, "transito:1"),
    ("TX100000074BR", "PED-2107", "Auto Peças Estrada",         "Porto Alegre/RS",   "Rota Sul Cargas",     4, 6, "transito:3"),
    ("TX100000082BR", "PED-2108", "Livraria Página Um",         "Recife/PE",         "LogVia Entregas",    10, 6, "transito:3"),
    ("TX100000090BR", "PED-2109", "Restaurante Sabor Caseiro",  "Fortaleza/CE",      "TransRápido Express", 9, 6, "transito:2"),
    ("TX100000104BR", "PED-2110", "Academia Corpo Ativo",       "Sorocaba/SP",       "Rota Sul Cargas",     3, 3, "saiu"),
    ("TX10000011BR",  "PED-2111", "Escola Saber Mais",          "Londrina/PR",       "LogVia Entregas",     2, 5, "invalido"),
    ("TX999999999BR", "PED-2112", "Loja Casa & Cia",            "Vitória/ES",        "TransRápido Express", 1, 4, "inexistente"),
    ("TX100000120BR", "PED-2113", "Clínica Bem Viver",          "Natal/RN",          "LogVia Entregas",     4, 8, "lento"),
    ("TX100000139BR", "PED-2114", "Construtora Base Forte",     "Uberlândia/MG",     "Rota Sul Cargas",     5, 7, "instavel"),
]

# As etapas que uma encomenda percorre, na ordem (como as estações de uma
# linha de metrô). O "local" muda conforme a etapa.
ETAPAS = [
    "Objeto postado",
    "Em trânsito para o centro de distribuição",
    "Chegou ao centro de distribuição",
    "Em trânsito para a cidade de destino",
    "Chegou à unidade de entrega",
]


def hora(dia, horas):
    """Devolve a data/hora em texto, no formato que as APIs costumam usar."""
    # Ex.: 2026-12-01 + 14 horas -> "2026-12-01T14:00:00"
    return datetime.combine(dia, datetime.min.time()).replace(hour=horas).isoformat()


def montar_eventos(cidade, envio, roteiro):
    """Cria a lista de eventos (o histórico) de uma encomenda, do mais novo ao mais antigo."""
    tipo, _, numero = roteiro.partition(":")   # "entregue:4" -> ("entregue", ":", "4")
    origem = "São Paulo/SP"                      # todas saem do nosso depósito
    eventos = []

    if tipo == "entregue":
        dias_ate_entrega = int(numero)
        # Etapas espalhadas entre o envio e a entrega.
        for i, etapa in enumerate(ETAPAS):
            dia = envio + timedelta(days=min(i, dias_ate_entrega - 1))
            local = origem if i < 3 else cidade
            eventos.append({"data_hora": hora(dia, 8 + i), "descricao": etapa, "local": local})
        dia_saida = envio + timedelta(days=dias_ate_entrega)
        eventos.append({"data_hora": hora(dia_saida, 8), "descricao": "Saiu para entrega ao destinatário", "local": cidade})
        eventos.append({"data_hora": hora(dia_saida, 15), "descricao": "Entregue ao destinatário", "local": cidade})

    elif tipo == "transito":
        etapas_feitas = int(numero)
        for i in range(etapas_feitas + 1):
            dia = envio + timedelta(days=i)
            local = origem if i < 3 else cidade
            eventos.append({"data_hora": hora(dia, 9 + i), "descricao": ETAPAS[i], "local": local})

    else:  # "saiu", "lento", "instavel" -> a caminho, já perto do destino
        for i, etapa in enumerate(ETAPAS):
            dia = min(envio + timedelta(days=i // 2), HOJE)
            local = origem if i < 3 else cidade
            eventos.append({"data_hora": hora(dia, 8 + i), "descricao": etapa, "local": local})
        if tipo == "saiu":
            eventos.append({"data_hora": hora(HOJE, 7), "descricao": "Saiu para entrega ao destinatário", "local": cidade})

    # As APIs de rastreio costumam mandar o evento MAIS RECENTE primeiro.
    eventos.reverse()
    return eventos


def main():
    PASTA_DADOS.mkdir(exist_ok=True)

    linhas_planilha = []
    banco_transportadora = {}

    for codigo, pedido, cliente, cidade, transp, dias_envio, prazo, roteiro in ENCOMENDAS:
        envio = HOJE - timedelta(days=dias_envio)
        previsao = envio + timedelta(days=prazo)

        # 1) Linha da planilha do vendedor (só o que ELE sabe).
        linhas_planilha.append({
            "codigo_rastreio": codigo,
            "pedido": pedido,
            "cliente": cliente,
            "cidade_destino": cidade,
            "transportadora": transp,
            "data_envio": envio,
            "previsao_entrega": previsao,
        })

        # 2) O que a transportadora sabe. Códigos "invalido" e "inexistente"
        #    NÃO entram: a transportadora nunca ouviu falar deles.
        if roteiro in ("invalido", "inexistente"):
            continue
        tipo = roteiro.split(":")[0]
        banco_transportadora[codigo] = {
            "transportadora": transp,
            "entregue": tipo == "entregue",
            # "simular" é só para a API de mentira: faz ela demorar ou falhar.
            "simular": tipo if tipo in ("lento", "instavel") else None,
            "eventos": montar_eventos(cidade, envio, roteiro),
        }

    # Salva a planilha. As datas viram datas de verdade no Excel.
    tabela = pd.DataFrame(linhas_planilha)
    tabela.to_excel(ARQUIVO_PLANILHA, index=False, sheet_name="Encomendas")

    # Salva o "banco" da transportadora em JSON (indent=2 deixa legível;
    # ensure_ascii=False mantém os acentos).
    ARQUIVO_API.write_text(
        json.dumps(banco_transportadora, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    print(f"✅ Planilha criada: {ARQUIVO_PLANILHA.relative_to(PASTA_PROJETO)} ({len(tabela)} encomendas)")
    print(f"✅ Dados da API simulada: {ARQUIVO_API.relative_to(PASTA_PROJETO)} ({len(banco_transportadora)} códigos)")
    print("   Datas calculadas a partir de hoje:", HOJE.strftime("%d/%m/%Y"))


if __name__ == "__main__":
    main()
