# =============================================================================
# dashboard_logistico.py
# -----------------------------------------------------------------------------
# O QUE ESTE ARQUIVO FAZ?
# Lê o histórico de entregas (dados/entregas.csv), confere se os dados estão
# corretos, calcula os INDICADORES da logística e monta um DASHBOARD (painel)
# numa página HTML que abre em qualquer navegador, sem precisar de servidor:
#   - % de entregas no prazo (comparado com a meta de 90%);
#   - atrasos: quantos, de quantos dias, de qual transportadora e rota;
#   - custo do frete: total, por entrega, por rota e por quilo;
#   - entregas que ainda estão na estrada e JÁ passaram do prazo;
#   - linhas do arquivo com problema (que ficaram de fora das contas).
#
# ANALOGIA: é o PAINEL DO CARRO. O motor (a operação) tem milhares de
# detalhes, mas o motorista só precisa bater o olho em poucos ponteiros:
# velocidade, combustível, temperatura. O dashboard é esse painel para o
# gerente de logística: em 10 segundos ele vê se está tudo bem ou onde agir.
#
# "ATUALIZADO AUTOMATICAMENTE": rodando com --observar, o script fica de
# olho no arquivo de entregas. Toda vez que alguém salva o CSV, o painel é
# refeito sozinho, e a página aberta no navegador se recarrega sozinha.
#
# COMO USAR (digite no terminal, dentro da pasta do projeto):
#   python dashboard_logistico.py                  -> gera saida/dashboard_logistico.html
#   python dashboard_logistico.py --abrir          -> gera e já abre no navegador
#   python dashboard_logistico.py --observar       -> refaz sozinho quando o CSV mudar
#   python dashboard_logistico.py --arquivo outro.csv
#   python dashboard_logistico.py --data-referencia 25/11/2026
# =============================================================================

# --- Ferramentas da biblioteca padrão (já vêm com o Python) ---

# argparse -> ler opções digitadas no terminal (como --abrir).
import argparse

# html -> "escape" protege textos que vão para a página (um "<" no nome de
# uma transportadora não pode virar código HTML por engano).
import html

# sys -> encerrar o programa com código de erro (sys.exit).
import sys

# time -> esperar alguns segundos entre uma checagem e outra (modo --observar).
import time

# webbrowser -> abrir a página no navegador padrão do computador.
import webbrowser

# datetime -> data e hora; timedelta -> uma "quantidade de dias".
from datetime import datetime, timedelta

# Path -> lidar com caminhos de pastas e arquivos em qualquer sistema.
from pathlib import Path

# --- Bibliotecas externas (instaladas pelo requirements.txt) ---

# pandas -> ler o CSV como TABELA e fazer contas por grupo (rota, semana...).
import pandas as pd

# plotly -> desenhar gráficos INTERATIVOS (passando o mouse aparece o valor).
# "graph_objects" é o jeito "peça por peça" de montar um gráfico.
import plotly.graph_objects as go


# -----------------------------------------------------------------------------
# CONFIGURAÇÕES
# -----------------------------------------------------------------------------
PASTA_PROJETO = Path(__file__).parent
ARQUIVO_ENTREGAS = PASTA_PROJETO / "dados" / "entregas.csv"
PASTA_SAIDA = PASTA_PROJETO / "saida"
ARQUIVO_DASHBOARD = PASTA_SAIDA / "dashboard_logistico.html"

# Meta da empresa: 90% das entregas dentro do prazo prometido.
META_NO_PRAZO = 0.90

# De quantos em quantos segundos o modo --observar olha o arquivo.
INTERVALO_OBSERVAR = 5

# Colunas que o CSV precisa ter.
COLUNAS = ["codigo", "data_envio", "prazo_dias", "data_entrega", "transportadora",
           "origem", "destino", "peso_kg", "valor_frete"]

# Situações possíveis de uma entrega.
NO_PRAZO = "No prazo"
ATRASADA = "Atrasada"
EM_TRANSITO = "Em trânsito"
TRANSITO_ATRASADA = "Em trânsito (atrasada)"

# Cores (testadas para quem tem daltonismo; verde/vermelho sempre vêm com
# texto ao lado, nunca sozinhos).
COR_PRINCIPAL = "#257de0"     # azul: barras comuns
COR_BOM = "#0aac23"           # verde: no prazo
COR_RUIM = "#dc3c3d"          # vermelho: atrasada
COR_TEXTO = "#191919"
COR_TEXTO_2 = "#666666"


# =============================================================================
# ERRO "DO NEGÓCIO"
# =============================================================================
# Um problema que IMPEDE o painel de ser feito (ex.: arquivo não existe).
# Criamos um tipo de erro só nosso para mostrar uma mensagem amigável no fim.
class ErroDados(Exception):
    """Problema no arquivo de entrada (a mensagem explica o que fazer)."""


# =============================================================================
# PASSO 1: LER E CONFERIR O ARQUIVO DE ENTREGAS
# =============================================================================
def converter_numero(texto):
    """Transforma texto em número. Aceita "1.234,56", "1234,56" ou "1234.56".
    Devolve None se não for um número."""
    texto = str(texto).strip()
    if "," in texto:
        # Formato brasileiro: o ponto separa milhar e a vírgula separa decimais.
        texto = texto.replace(".", "").replace(",", ".")
    try:
        return float(texto)
    except ValueError:
        return None


def converter_data(texto):
    """Transforma "05/09/2026" numa data de verdade. Devolve None se for
    impossível (ex.: "31/11/2026", porque novembro só tem 30 dias)."""
    try:
        # strptime = "string parse time": lê o texto seguindo o molde dado.
        return datetime.strptime(str(texto).strip(), "%d/%m/%Y")
    except ValueError:
        return None


def validar_linha(linha, codigos_vistos):
    """Confere UMA linha do CSV. Devolve (entrega, None) se estiver tudo
    certo, ou (None, motivo) se tiver problema.

    ANALOGIA: é o porteiro conferindo o crachá. Se faltar algo, a pessoa
    não entra, mas o porteiro anota o motivo no caderno."""
    codigo = linha["codigo"].strip()
    if not codigo:
        return None, "Entrega sem código"
    if codigo in codigos_vistos:
        return None, "Código repetido (entrega lançada duas vezes)"

    envio = converter_data(linha["data_envio"])
    if envio is None:
        return None, f"Data de envio inválida: '{linha['data_envio']}'"

    # Data de entrega VAZIA é normal: a carga ainda está na estrada.
    entrega = None
    if linha["data_entrega"].strip():
        entrega = converter_data(linha["data_entrega"])
        if entrega is None:
            return None, f"Data de entrega inválida: '{linha['data_entrega']}'"
        if entrega < envio:
            return None, "Entregue antes de ser enviada (datas trocadas?)"

    prazo = converter_numero(linha["prazo_dias"])
    if prazo is None or prazo < 0 or prazo != int(prazo):
        return None, f"Prazo inválido: '{linha['prazo_dias']}'"

    for coluna in ("transportadora", "origem", "destino"):
        if not linha[coluna].strip():
            return None, f"Campo '{coluna}' em branco"

    peso = converter_numero(linha["peso_kg"])
    if peso is None or peso <= 0:
        return None, f"Peso inválido: '{linha['peso_kg']}'"

    frete = converter_numero(linha["valor_frete"])
    if frete is None or frete < 0:
        return None, f"Valor de frete inválido: '{linha['valor_frete']}'"

    # Passou por todas as conferências: devolvemos um dicionário "limpo",
    # com números como números e datas como datas.
    codigos_vistos.add(codigo)
    return {
        "codigo": codigo,
        "data_envio": envio,
        "prazo_dias": int(prazo),
        "data_entrega": entrega,
        "transportadora": linha["transportadora"].strip(),
        "rota": f"{linha['origem'].strip()} → {linha['destino'].strip()}",
        "destino": linha["destino"].strip(),
        "peso_kg": peso,
        "valor_frete": frete,
    }, None


def ler_entregas(caminho):
    """Lê o CSV e separa as linhas BOAS das linhas COM PROBLEMA.
    Devolve (tabela_de_entregas, lista_de_problemas)."""
    caminho = Path(caminho)
    if not caminho.exists():
        raise ErroDados(
            f"Arquivo de entregas não encontrado: {caminho}\n"
            "   Rode primeiro: python gerar_dados.py"
        )

    # dtype=str -> lê TUDO como texto; nós mesmos conferimos cada valor.
    # keep_default_na=False -> célula vazia vira "" (e não NaN).
    try:
        tabela = pd.read_csv(caminho, dtype=str, keep_default_na=False, encoding="utf-8-sig")
    except (pd.errors.ParserError, UnicodeDecodeError) as erro:
        raise ErroDados(
            f"Não consegui ler {caminho.name}: o arquivo parece estar com defeito.\n"
            f"   Detalhe técnico: {erro}\n"
            "   Dica: no Excel, salve como 'CSV UTF-8 (separado por vírgulas)'."
        )
    except pd.errors.EmptyDataError:
        raise ErroDados(f"O arquivo {caminho.name} está vazio.")

    # set() = conjunto. "A - B" responde: o que tem em A e não tem em B?
    faltando = set(COLUNAS) - set(tabela.columns)
    if faltando:
        raise ErroDados(
            f"O arquivo {caminho.name} não tem as colunas: {', '.join(sorted(faltando))}\n"
            f"   Colunas esperadas: {', '.join(COLUNAS)}"
        )

    entregas, problemas = [], []
    codigos_vistos = set()
    # to_dict("records") transforma a tabela numa lista de dicionários,
    # um por linha. start=2 porque a linha 1 do arquivo é o cabeçalho.
    for numero_linha, linha in enumerate(tabela.to_dict("records"), start=2):
        entrega, motivo = validar_linha(linha, codigos_vistos)
        if entrega:
            entregas.append(entrega)
        else:
            problemas.append({"Linha": numero_linha, "Código": linha["codigo"], "Motivo": motivo})

    if not entregas:
        raise ErroDados(
            f"Nenhuma linha válida em {caminho.name} ({len(problemas)} com problema).\n"
            "   Confira o formato: datas como 05/09/2026 e números como 1234,56."
        )
    return pd.DataFrame(entregas), problemas


# =============================================================================
# PASSO 2: CALCULAR A SITUAÇÃO DE CADA ENTREGA E OS INDICADORES
# =============================================================================
def classificar(entregas, data_referencia):
    """Acrescenta à tabela: data prevista, situação e dias de atraso.

    ANALOGIA: é o professor corrigindo a prova com o gabarito. O "gabarito"
    é a data prevista (envio + prazo prometido); a "resposta" é a data em que
    a carga chegou de verdade."""
    tabela = entregas.copy()       # copy() -> não mexe na tabela original
    # pd.to_timedelta transforma "3" em "3 dias", para somar com a data.
    tabela["data_prevista"] = tabela["data_envio"] + pd.to_timedelta(tabela["prazo_dias"], unit="D")

    situacoes, atrasos = [], []
    for linha in tabela.itertuples():          # uma linha de cada vez
        if pd.notna(linha.data_entrega):       # notna = "não está vazio"
            atraso = (linha.data_entrega - linha.data_prevista).days
            situacoes.append(ATRASADA if atraso > 0 else NO_PRAZO)
        else:
            # Ainda na estrada: comparamos com a data de referência ("hoje").
            atraso = (data_referencia - linha.data_prevista).days
            situacoes.append(TRANSITO_ATRASADA if atraso > 0 else EM_TRANSITO)
        atrasos.append(max(atraso, 0))         # chegou antes = 0 dias de atraso

    tabela["situacao"] = situacoes
    tabela["dias_atraso"] = atrasos
    # "Semana" = segunda-feira da semana do envio (para agrupar no gráfico).
    # day_of_week devolve 0 na segunda, 1 na terça... então voltamos esses dias.
    tabela["semana"] = tabela["data_envio"] - pd.to_timedelta(tabela["data_envio"].dt.day_of_week, unit="D")
    return tabela


def calcular_indicadores(tabela):
    """Os números grandes do topo do painel (os "ponteiros")."""
    entregues = tabela[tabela["situacao"].isin([NO_PRAZO, ATRASADA])]
    atrasadas = tabela[tabela["situacao"] == ATRASADA]
    return {
        "total": len(tabela),
        "entregues": len(entregues),
        # Média de True/False = proporção de True (True vale 1, False vale 0).
        # Se nada foi entregue ainda, não dá para calcular: fica "vazio" (NaN).
        "pct_no_prazo": (entregues["situacao"] == NO_PRAZO).mean() if len(entregues) else float("nan"),
        "atrasadas": len(atrasadas),
        "atraso_medio": atrasadas["dias_atraso"].mean() if len(atrasadas) else 0,
        "em_transito": int(tabela["situacao"].isin([EM_TRANSITO, TRANSITO_ATRASADA]).sum()),
        "transito_atrasadas": int((tabela["situacao"] == TRANSITO_ATRASADA).sum()),
        "custo_total": tabela["valor_frete"].sum(),
        "custo_medio": tabela["valor_frete"].mean(),
        "custo_kg": tabela["valor_frete"].sum() / tabela["peso_kg"].sum(),
    }


def resumo_por(tabela, coluna):
    """Agrupa as entregas por transportadora ou por rota e calcula os
    indicadores de cada grupo.

    ANALOGIA: é separar as notas da turma por sala e tirar a média de cada
    sala. groupby() faz a separação; agg() faz as contas de cada pilha."""
    tabela = tabela.assign(
        # Colunas de apoio: 1 se a entrega foi entregue / no prazo, 0 se não.
        entregue=tabela["situacao"].isin([NO_PRAZO, ATRASADA]).astype(int),
        no_prazo=(tabela["situacao"] == NO_PRAZO).astype(int),
        atrasada=(tabela["situacao"] == ATRASADA).astype(int),
        atraso_se_atrasou=tabela["dias_atraso"].where(tabela["situacao"] == ATRASADA),
    )
    grupos = tabela.groupby(coluna).agg(
        entregas=("codigo", "count"),
        entregues=("entregue", "sum"),
        no_prazo=("no_prazo", "sum"),
        atrasadas=("atrasada", "sum"),
        atraso_medio=("atraso_se_atrasou", "mean"),
        custo_total=("valor_frete", "sum"),
        custo_medio=("valor_frete", "mean"),
        peso_total=("peso_kg", "sum"),
        prazo_prometido=("prazo_dias", "mean"),
    )
    grupos["pct_no_prazo"] = grupos["no_prazo"] / grupos["entregues"]
    grupos["custo_kg"] = grupos["custo_total"] / grupos["peso_total"]
    grupos["atraso_medio"] = grupos["atraso_medio"].fillna(0)   # sem atraso = 0
    return grupos.reset_index()


# =============================================================================
# PASSO 3: OS GRÁFICOS
# =============================================================================
# Todo gráfico do plotly é uma "Figure" (a folha) com "traces" (os desenhos:
# barras, linhas...) e um "layout" (título, eixos, legenda, margens).
def estilo_padrao(figura, titulo, altura=360):
    """Aplica o mesmo visual a todos os gráficos (como um molde)."""
    figura.update_layout(
        title=dict(text=titulo, font=dict(size=16, color=COR_TEXTO), x=0, xanchor="left"),
        template="plotly_white",
        height=altura,
        margin=dict(l=10, r=20, t=60, b=10),
        font=dict(family="system-ui, -apple-system, Segoe UI, sans-serif", color=COR_TEXTO_2),
        # separators=",." -> números no jeito brasileiro: 1.234,56
        separators=",.",
        hoverlabel=dict(font_size=13),
        legend=dict(orientation="h", y=1.02, yanchor="bottom", x=1, xanchor="right", traceorder="normal"),
        bargap=0.25,
    )
    figura.update_xaxes(showgrid=False, linecolor="#c2c2c2")
    figura.update_yaxes(gridcolor="#e7e7e7", zeroline=False)
    return figura


def grafico_semanas(tabela):
    """Barras empilhadas: entregas de cada semana, no prazo x atrasadas."""
    entregues = tabela[tabela["situacao"].isin([NO_PRAZO, ATRASADA])]
    # crosstab conta quantas entregas há em cada combinação semana x situação.
    contagem = pd.crosstab(entregues["semana"], entregues["situacao"])
    rotulos = [semana.strftime("%d/%m") for semana in contagem.index]

    figura = go.Figure()
    for situacao, cor in ((NO_PRAZO, COR_BOM), (ATRASADA, COR_RUIM)):
        valores = contagem[situacao] if situacao in contagem else [0] * len(contagem)
        figura.add_trace(go.Bar(
            x=rotulos, y=valores, name=situacao, marker_color=cor,
            marker_line=dict(color="white", width=1),     # fresta branca entre blocos
            hovertemplate="Semana de %{x}<br>" + situacao + ": %{y} entregas<extra></extra>",
        ))
    figura.update_layout(barmode="stack")
    figura.update_xaxes(title_text="Semana do envio (começando na segunda)")
    figura.update_yaxes(title_text="Entregas")
    return estilo_padrao(figura, "Entregas por semana: no prazo x atrasadas")


def grafico_transportadoras(por_transportadora):
    """Barras deitadas: % no prazo de cada transportadora + linha da meta."""
    dados = por_transportadora.sort_values("pct_no_prazo")
    figura = go.Figure(go.Bar(
        x=dados["pct_no_prazo"], y=dados["transportadora"], orientation="h",
        marker_color=COR_PRINCIPAL,
        text=[f"{valor:.0%}".replace(".", ",") for valor in dados["pct_no_prazo"]],
        textposition="outside", cliponaxis=False,
        # customdata = informações extras que só aparecem ao passar o mouse.
        customdata=dados[["entregues", "atrasadas", "atraso_medio"]],
        hovertemplate=("<b>%{y}</b><br>No prazo: %{x:.1%}<br>Entregues: %{customdata[0]}"
                       "<br>Atrasadas: %{customdata[1]}"
                       "<br>Atraso médio: %{customdata[2]:.1f} dias<extra></extra>"),
    ))
    # Linha tracejada vertical marcando a meta (90%).
    figura.add_vline(x=META_NO_PRAZO, line_dash="dash", line_color=COR_TEXTO_2,
                     annotation_text=f"Meta {META_NO_PRAZO:.0%}", annotation_position="top")
    figura.update_xaxes(tickformat=".0%", range=[0, 1.08], title_text="Entregas no prazo")
    return estilo_padrao(figura, "Pontualidade por transportadora")


def grafico_rotas_custo(por_rota):
    """Barras deitadas: custo médio de uma entrega em cada rota."""
    dados = por_rota.sort_values("custo_medio")
    figura = go.Figure(go.Bar(
        x=dados["custo_medio"], y=dados["rota"], orientation="h",
        marker_color=COR_PRINCIPAL,
        text=[reais(valor, casas=0) for valor in dados["custo_medio"]],
        textposition="outside", cliponaxis=False,
        customdata=dados[["entregas", "custo_total", "custo_kg"]],
        hovertemplate=("<b>%{y}</b><br>Custo médio: R$ %{x:,.2f}<br>Entregas: %{customdata[0]}"
                       "<br>Custo total: R$ %{customdata[1]:,.2f}"
                       "<br>Custo por kg: R$ %{customdata[2]:,.2f}<extra></extra>"),
    ))
    figura.update_xaxes(tickprefix="R$ ", tickformat=",.0f", title_text="Custo médio por entrega",
                        range=[0, dados["custo_medio"].max() * 1.18])
    return estilo_padrao(figura, "Custo do frete por rota")


def grafico_rotas_atraso(por_rota):
    """Barras deitadas: atraso médio (em dias) das entregas que atrasaram."""
    dados = por_rota.sort_values("atraso_medio")
    figura = go.Figure(go.Bar(
        x=dados["atraso_medio"], y=dados["rota"], orientation="h",
        marker_color=COR_PRINCIPAL,
        text=[f"{numero_br(valor)} d" for valor in dados["atraso_medio"]],
        textposition="outside", cliponaxis=False,
        customdata=dados[["atrasadas", "entregues", "prazo_prometido"]],
        hovertemplate=("<b>%{y}</b><br>Atraso médio: %{x:.1f} dias"
                       "<br>Atrasadas: %{customdata[0]} de %{customdata[1]}"
                       "<br>Prazo prometido: %{customdata[2]:.0f} dias<extra></extra>"),
    ))
    figura.update_xaxes(title_text="Dias além do prazo (só entregas atrasadas)",
                        range=[0, max(dados["atraso_medio"].max(), 1) * 1.2])
    return estilo_padrao(figura, "Atraso médio por rota")


# =============================================================================
# PASSO 4: MONTAR A PÁGINA HTML
# =============================================================================
def reais(valor, casas=2):
    """Formata dinheiro no jeito brasileiro: R$ 1.234,56."""
    texto = f"{valor:,.{casas}f}"                       # 1,234.56 (jeito americano)
    # Troca vírgula <-> ponto usando um caractere "coringa" no meio.
    return "R$ " + texto.replace(",", "#").replace(".", ",").replace("#", ".")


def pct(valor):
    """Formata porcentagem: 0.873 -> 87,3%. Sem valor (NaN) vira "—"."""
    if pd.isna(valor):
        return "—"
    return f"{valor:.1%}".replace(".", ",")


def numero_br(valor, casas=1):
    """Formata número com vírgula decimal: 2.35 -> "2,4"."""
    return f"{valor:.{casas}f}".replace(".", ",")


def cartao(titulo, valor, detalhe, alerta=False):
    """Um "cartão" de indicador do topo do painel (número grande + legenda)."""
    classe = "cartao alerta" if alerta else "cartao"
    return (f'<div class="{classe}"><div class="cartao-titulo">{titulo}</div>'
            f'<div class="cartao-valor">{valor}</div>'
            f'<div class="cartao-detalhe">{detalhe}</div></div>')


def tabela_html(linhas, colunas):
    """Transforma uma lista de dicionários numa tabela HTML simples."""
    if not linhas:
        return '<p class="vazio">Nenhum item. ✔</p>'
    cabecalho = "".join(f"<th>{html.escape(coluna)}</th>" for coluna in colunas)
    corpo = ""
    for linha in linhas:
        celulas = "".join(f"<td>{html.escape(str(linha[coluna]))}</td>" for coluna in colunas)
        corpo += f"<tr>{celulas}</tr>"
    return f"<table><thead><tr>{cabecalho}</tr></thead><tbody>{corpo}</tbody></table>"


def montar_pagina(tabela, indicadores, por_rota, por_transportadora, problemas,
                  data_referencia, arquivo_origem, recarregar):
    """Junta tudo (cartões, gráficos e tabelas) numa página HTML só."""
    ind = indicadores
    abaixo_meta = ind["pct_no_prazo"] < META_NO_PRAZO

    # --- Cartões do topo ---
    cartoes = "".join([
        cartao("Entregas no período", f"{ind['total']}",
               f"{ind['entregues']} entregues · {ind['em_transito']} em trânsito"),
        cartao("Entregas no prazo", pct(ind["pct_no_prazo"]),
               ("▼ abaixo" if abaixo_meta else "▲ acima") + f" da meta de {META_NO_PRAZO:.0%}",
               alerta=abaixo_meta),
        cartao("Entregas atrasadas", f"{ind['atrasadas']}",
               f"atraso médio de {numero_br(ind['atraso_medio'])} dias"),
        cartao("Em trânsito e já atrasadas", f"{ind['transito_atrasadas']}",
               "cobrar a transportadora hoje", alerta=ind["transito_atrasadas"] > 0),
        cartao("Custo total de frete", reais(ind["custo_total"], casas=0),
               f"{reais(ind['custo_medio'])} por entrega"),
        cartao("Custo por quilo", reais(ind["custo_kg"]), "frete ÷ peso transportado"),
    ])

    # --- Gráficos (cada um vira um pedaço de HTML) ---
    # O primeiro gráfico leva junto o "motor" do plotly (include_plotlyjs=True),
    # e os outros reaproveitam. Assim a página funciona até SEM internet.
    figuras = [grafico_semanas(tabela), grafico_transportadoras(por_transportadora),
               grafico_rotas_custo(por_rota), grafico_rotas_atraso(por_rota)]
    configuracao = {"displaylogo": False, "responsive": True}
    graficos = "".join(
        f'<div class="grafico">{figura.to_html(full_html=False, include_plotlyjs=(i == 0), config=configuracao,
                       default_width="100%")}</div>'
        for i, figura in enumerate(figuras)
    )

    # --- Tabela por rota ---
    linhas_rota = [{
        "Rota": linha.rota,
        "Entregas": linha.entregas,
        "No prazo": pct(linha.pct_no_prazo),
        "Atraso médio": f"{numero_br(linha.atraso_medio)} dias",
        "Custo total": reais(linha.custo_total),
        "Custo médio": reais(linha.custo_medio),
        "Custo por kg": reais(linha.custo_kg),
    } for linha in por_rota.sort_values("custo_total", ascending=False).itertuples()]

    # --- Entregas na estrada que já passaram do prazo ---
    pendentes = tabela[tabela["situacao"] == TRANSITO_ATRASADA].sort_values("dias_atraso", ascending=False)
    linhas_pendentes = [{
        "Código": linha.codigo,
        "Transportadora": linha.transportadora,
        "Rota": linha.rota,
        "Enviada em": linha.data_envio.strftime("%d/%m/%Y"),
        "Previsão era": linha.data_prevista.strftime("%d/%m/%Y"),
        "Dias de atraso": linha.dias_atraso,
    } for linha in pendentes.itertuples()]

    periodo = (f"{tabela['data_envio'].min():%d/%m/%Y} a {tabela['data_envio'].max():%d/%m/%Y}")
    gerado = datetime.now().strftime("%d/%m/%Y às %H:%M:%S")
    # Com --observar, a página pede ao navegador para se recarregar sozinha.
    meta_recarregar = (f'<meta http-equiv="refresh" content="{INTERVALO_OBSERVAR * 2}">'
                       if recarregar else "")
    aviso_problemas = (f"⚠️ {len(problemas)} linha(s) do arquivo ficaram FORA das contas: "
                       "corrija e o painel se atualiza." if problemas else "")

    # Um texto entre três aspas pode ter várias linhas. O f na frente permite
    # colocar variáveis no meio com {chaves}. Chaves "de verdade" do CSS
    # precisam ser dobradas: {{ e }}.
    return f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
{meta_recarregar}
<title>Dashboard logístico</title>
<style>
  body {{ margin: 0; background: #f9f9f9; color: {COR_TEXTO};
         font-family: system-ui, -apple-system, "Segoe UI", sans-serif; }}
  main {{ max-width: 1240px; margin: 0 auto; padding: 28px 24px 48px; }}
  h1 {{ margin: 0 0 4px; font-size: 26px; }}
  h2 {{ font-size: 18px; margin: 36px 0 12px; }}
  .sub {{ color: {COR_TEXTO_2}; margin: 0 0 20px; font-size: 14px; }}
  .aviso {{ background: #fff4e0; border: 1px solid #f2c675; border-radius: 8px;
           padding: 10px 14px; margin-bottom: 20px; font-size: 14px; }}
  .cartoes {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap: 12px; }}
  .cartao {{ background: #fff; border: 1px solid rgba(11,11,11,.10); border-radius: 10px; padding: 14px 16px; }}
  .cartao.alerta {{ border-left: 4px solid {COR_RUIM}; }}
  .cartao-titulo {{ font-size: 13px; color: {COR_TEXTO_2}; }}
  .cartao-valor {{ font-size: 28px; font-weight: 650; margin: 6px 0 2px; }}
  .cartao-detalhe {{ font-size: 13px; color: {COR_TEXTO_2}; }}
  .graficos {{ display: grid; grid-template-columns: 1fr 1fr; gap: 16px; margin-top: 20px; }}
  @media (max-width: 900px) {{ .graficos {{ grid-template-columns: 1fr; }} }}
  .grafico {{ background: #fff; border: 1px solid rgba(11,11,11,.10); border-radius: 10px; padding: 8px 10px; min-width: 0; }}
  .grafico .plotly-graph-div {{ width: 100% !important; }}
  table {{ border-collapse: collapse; width: 100%; background: #fff; font-size: 14px;
          border: 1px solid rgba(11,11,11,.10); font-variant-numeric: tabular-nums; }}
  th, td {{ text-align: left; padding: 8px 10px; border-bottom: 1px solid #e7e7e7; }}
  th {{ background: #f2f2f2; font-weight: 600; }}
  .vazio {{ color: {COR_TEXTO_2}; }}
  footer {{ margin-top: 36px; font-size: 13px; color: {COR_TEXTO_2}; }}
</style>
</head>
<body>
<main>
  <h1>🚚 Dashboard logístico</h1>
  <p class="sub">Entregas enviadas de {periodo} · situação em {data_referencia:%d/%m/%Y}
     · atualizado em {gerado} · dados fictícios</p>
  {f'<div class="aviso">{aviso_problemas}</div>' if aviso_problemas else ''}
  <div class="cartoes">{cartoes}</div>
  <div class="graficos">{graficos}</div>

  <h2>Resumo por rota</h2>
  {tabela_html(linhas_rota, list(linhas_rota[0]) if linhas_rota else [])}

  <h2>Em trânsito e já atrasadas ({len(linhas_pendentes)})</h2>
  {tabela_html(linhas_pendentes, ["Código", "Transportadora", "Rota", "Enviada em", "Previsão era", "Dias de atraso"])}

  <h2>Linhas com problema no arquivo ({len(problemas)})</h2>
  {tabela_html(problemas, ["Linha", "Código", "Motivo"])}

  <footer>Fonte: {html.escape(arquivo_origem.name)} · gerado por dashboard_logistico.py</footer>
</main>
</body>
</html>"""


# =============================================================================
# PASSO 5: JUNTAR TUDO
# =============================================================================
def gerar_dashboard(arquivo, data_referencia_texto, recarregar=False):
    """Faz o painel inteiro uma vez: lê, confere, calcula e salva."""
    entregas, problemas = ler_entregas(arquivo)

    # "Hoje", para saber se uma carga em trânsito já passou do prazo.
    # Se a pessoa não disser, usamos a última data que aparece no arquivo
    # (o dia em que o caderno foi preenchido pela última vez).
    if data_referencia_texto:
        data_referencia = converter_data(data_referencia_texto)
        if data_referencia is None:
            raise ErroDados(f"Data de referência inválida: '{data_referencia_texto}'. Use dd/mm/aaaa.")
    else:
        datas = pd.concat([entregas["data_envio"], entregas["data_entrega"]]).dropna()
        data_referencia = datas.max()

    tabela = classificar(entregas, data_referencia)
    indicadores = calcular_indicadores(tabela)
    por_rota = resumo_por(tabela, "rota")
    por_transportadora = resumo_por(tabela, "transportadora")

    pagina = montar_pagina(tabela, indicadores, por_rota, por_transportadora, problemas,
                           data_referencia, Path(arquivo), recarregar)
    PASTA_SAIDA.mkdir(exist_ok=True)
    try:
        ARQUIVO_DASHBOARD.write_text(pagina, encoding="utf-8")
    except OSError as erro:
        raise ErroDados(f"Não consegui salvar {ARQUIVO_DASHBOARD.name}: {erro}")

    # --- Resumo no terminal ---
    ind = indicadores
    print(f"\n📦 {ind['total']} entregas válidas lidas"
          + (f" ({len(problemas)} linha(s) com problema ficaram de fora)" if problemas else ""))
    for problema in problemas:
        print(f"   ⚠️ linha {problema['Linha']} ({problema['Código'] or 'sem código'}): {problema['Motivo']}")
    simbolo = "✅" if ind["pct_no_prazo"] >= META_NO_PRAZO else "🔴"   # NaN >= 0.9 dá False
    print(f"\n{simbolo} No prazo: {pct(ind['pct_no_prazo'])} (meta {META_NO_PRAZO:.0%})"
          f"   ⏰ Atrasadas: {ind['atrasadas']} (média de {numero_br(ind['atraso_medio'])} dias)")
    print(f"🚛 Em trânsito: {ind['em_transito']}, sendo {ind['transito_atrasadas']} já fora do prazo")
    print(f"💰 Frete: {reais(ind['custo_total'])} no total · {reais(ind['custo_medio'])} por entrega"
          f" · {reais(ind['custo_kg'])} por kg")
    pior = por_transportadora.sort_values("pct_no_prazo").iloc[0]
    cara = por_rota.sort_values("custo_kg").iloc[-1]
    print(f"🔎 Menos pontual: {pior['transportadora']} ({pct(pior['pct_no_prazo'])} no prazo)")
    print(f"🔎 Rota mais cara por kg: {cara['rota']} ({reais(cara['custo_kg'])}/kg)")
    print(f"\n📊 Dashboard: {ARQUIVO_DASHBOARD.relative_to(PASTA_PROJETO)}")


def observar(arquivo, data_referencia_texto):
    """Modo "atualização automática": refaz o painel sempre que o CSV mudar.

    ANALOGIA: é o vigia que dá uma olhada na porta a cada 5 segundos. Ele não
    abre a porta toda hora; só olha se o "carimbo de hora" mudou. O sistema
    operacional guarda, para cada arquivo, a hora da última modificação
    (st_mtime). Se mudou, alguém salvou o arquivo: hora de refazer o painel."""
    arquivo = Path(arquivo)
    ultima_modificacao = None
    print(f"👀 Observando {arquivo.name} a cada {INTERVALO_OBSERVAR} s. "
          "Aperte Ctrl+C para parar.")
    try:
        while True:                                   # repete "para sempre"
            try:
                modificacao = arquivo.stat().st_mtime
            except FileNotFoundError:
                modificacao = "sumiu"
            if modificacao != ultima_modificacao:
                ultima_modificacao = modificacao
                print(f"\n🔄 {datetime.now():%H:%M:%S} mudança detectada, refazendo o painel...")
                try:
                    gerar_dashboard(arquivo, data_referencia_texto, recarregar=True)
                except ErroDados as erro:
                    # No modo vigia, um erro NÃO para o programa: avisamos e
                    # esperamos a pessoa corrigir o arquivo.
                    print(f"❌ {erro}\n   (continuo observando: corrija e salve o arquivo)")
            time.sleep(INTERVALO_OBSERVAR)            # espera antes de olhar de novo
    except KeyboardInterrupt:                         # Ctrl+C
        print("\n👋 Observação encerrada.")


def main():
    parser = argparse.ArgumentParser(description="Gera o dashboard de indicadores logísticos (HTML).")
    parser.add_argument("--arquivo", default=ARQUIVO_ENTREGAS,
                        help="CSV de entregas (padrão: dados/entregas.csv)")
    parser.add_argument("--data-referencia", default=None,
                        help="'Hoje' para as cargas em trânsito, ex.: 25/11/2026 "
                             "(padrão: última data do arquivo)")
    parser.add_argument("--abrir", action="store_true", help="abre o painel no navegador")
    parser.add_argument("--observar", action="store_true",
                        help="refaz o painel sozinho sempre que o CSV for salvo")
    args = parser.parse_args()

    if args.observar:
        if args.abrir:
            # Gera uma vez antes, para o navegador ter o que abrir.
            gerar_dashboard(args.arquivo, args.data_referencia, recarregar=True)
            webbrowser.open(ARQUIVO_DASHBOARD.resolve().as_uri())
        observar(args.arquivo, args.data_referencia)
        return

    gerar_dashboard(args.arquivo, args.data_referencia)
    if args.abrir:
        # as_uri() transforma o caminho em endereço "file:///..." para o navegador.
        webbrowser.open(ARQUIVO_DASHBOARD.resolve().as_uri())


if __name__ == "__main__":
    # Erros "esperados" viram uma mensagem amigável, sem aquele texto técnico
    # enorme (traceback) que assusta quem não é programador.
    try:
        main()
    except ErroDados as erro:
        print(f"\n❌ {erro}")
        sys.exit(1)
