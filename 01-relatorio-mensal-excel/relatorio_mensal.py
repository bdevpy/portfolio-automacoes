# =============================================================================
# relatorio_mensal.py
# -----------------------------------------------------------------------------
# O QUE ESTE ARQUIVO FAZ?
# Lê o CSV de vendas e despesas do mês e cria AUTOMATICAMENTE um relatório
# em Excel (.xlsx) com resumo, tabelas por categoria e GRÁFICOS.
#
# ANALOGIA: imagine um assistente que recebe uma pilha de notas fiscais
# bagunçadas, separa tudo em montinhos (vendas x despesas, por categoria),
# soma cada montinho e entrega uma pasta bonita com gráficos para o chefe.
# Esse assistente é este script. Ele faz em 2 segundos o que levaria 1 hora.
# =============================================================================

# sys -> ferramenta para ler o que foi digitado no terminal (argumentos).
import sys

# Path -> lidar com caminhos de pastas/arquivos.
from pathlib import Path

# pandas -> a "calculadora de planilhas" do Python. Lê, filtra, agrupa e soma tabelas.
# "as pd" = um apelido curto, para escrever pd em vez de pandas toda hora.
import pandas as pd

# openpyxl -> ferramenta para "decorar" o Excel: cores, negrito, largura e gráficos.
from openpyxl import load_workbook
from openpyxl.chart import BarChart, LineChart, PieChart, Reference
from openpyxl.styles import Font, PatternFill, Alignment


# -----------------------------------------------------------------------------
# CONFIGURAÇÕES
# -----------------------------------------------------------------------------
PASTA_PROJETO = Path(__file__).parent
ARQUIVO_PADRAO = PASTA_PROJETO / "dados" / "transacoes_2026_11.csv"
PASTA_RELATORIOS = PASTA_PROJETO / "relatorios"

# Formato de dinheiro brasileiro que o Excel entende (R$ 1.234,56).
FORMATO_REAIS = '"R$" #,##0.00'

# Cor do cabeçalho em código hexadecimal (um "código de tinta": 1F4E78 = azul-escuro).
COR_CABECALHO = "1F4E78"


# =============================================================================
# ETAPA 1: LER OS DADOS
# =============================================================================
def ler_dados(caminho):
    """Lê o CSV e devolve uma TABELA do pandas (chamada DataFrame)."""

    # DataFrame = uma tabela, igual a uma aba do Excel: linhas e colunas.
    # parse_dates diz ao pandas: "a coluna 'data' contém datas, não texto comum".
    tabela = pd.read_csv(caminho, parse_dates=["data"])

    # Verificação de segurança: o arquivo tem as colunas que esperamos?
    colunas_esperadas = {"data", "tipo", "categoria", "descricao", "valor"}
    faltando = colunas_esperadas - set(tabela.columns)  # o que está faltando?
    if faltando:
        # "raise" = parar o programa e avisar o erro com uma mensagem clara.
        raise ValueError(f"O arquivo não tem as colunas: {faltando}")

    return tabela


# =============================================================================
# ETAPA 2: CALCULAR (o "cérebro" do relatório)
# =============================================================================
def calcular_resumo(tabela):
    """Calcula os números principais do mês e devolve um dicionário."""

    # Filtro: tabela[condição] = "me dê só as linhas onde a condição é verdadeira".
    # É como usar o filtro do Excel na coluna "tipo".
    vendas = tabela[tabela["tipo"] == "Venda"]
    despesas = tabela[tabela["tipo"] == "Despesa"]

    # .sum() soma uma coluna inteira (como a função SOMA do Excel).
    total_vendas = vendas["valor"].sum()
    total_despesas = despesas["valor"].sum()
    lucro = total_vendas - total_despesas

    # Margem = quanto do que vendemos virou lucro, em porcentagem.
    # O "if ... else" evita dividir por zero se não houver vendas.
    margem = (lucro / total_vendas) if total_vendas > 0 else 0

    # Devolvemos tudo num dicionário: cada "etiqueta" com seu valor.
    return {
        "Total de vendas": total_vendas,
        "Total de despesas": total_despesas,
        "Lucro (vendas - despesas)": lucro,
        "Margem de lucro": margem,
        "Quantidade de vendas": len(vendas),          # len = contar linhas
        "Ticket médio (valor médio por venda)": vendas["valor"].mean(),  # mean = média
    }


def agrupar_por_categoria(tabela, tipo):
    """Soma os valores de cada categoria de um tipo (Venda ou Despesa)."""

    # 1) filtra só o tipo pedido
    # 2) groupby("categoria") = separa em "montinhos", um por categoria
    # 3) ["valor"].sum() = soma cada montinho
    # 4) sort_values = ordena do maior para o menor
    # 5) reset_index = transforma o resultado de volta numa tabela normal
    resultado = (
        tabela[tabela["tipo"] == tipo]
        .groupby("categoria")["valor"]
        .sum()
        .sort_values(ascending=False)
        .reset_index()
    )
    # Renomeia as colunas para nomes bonitos que aparecerão no Excel.
    resultado.columns = ["Categoria", "Total (R$)"]
    return resultado


def agrupar_por_dia(tabela):
    """Monta uma tabela com vendas e despesas de cada dia do mês."""

    # pivot_table = "tabela dinâmica" do Excel, feita em uma linha!
    # index = o que vira LINHA (os dias); columns = o que vira COLUNA (Venda/Despesa).
    # fill_value=0 = se num dia não houve despesa, coloca 0 em vez de vazio.
    por_dia = tabela.pivot_table(
        index="data", columns="tipo", values="valor", aggfunc="sum", fill_value=0
    ).reset_index()

    # Garante que as duas colunas existem (mesmo que um mês não tenha despesas).
    for coluna in ["Venda", "Despesa"]:
        if coluna not in por_dia.columns:
            por_dia[coluna] = 0

    # Mostra a data como texto "01/11" (dia/mês), mais fácil de ler no gráfico.
    por_dia["Dia"] = por_dia["data"].dt.strftime("%d/%m")
    por_dia = por_dia[["Dia", "Venda", "Despesa"]]
    por_dia.columns = ["Dia", "Vendas (R$)", "Despesas (R$)"]
    return por_dia


# =============================================================================
# ETAPA 3: SALVAR NO EXCEL (pandas escreve os dados)
# =============================================================================
def salvar_excel(caminho, resumo, vendas_cat, despesas_cat, por_dia, tabela):
    """Cria o arquivo Excel com uma aba para cada tabela."""

    # Transforma o dicionário do resumo numa tabela de 2 colunas.
    tabela_resumo = pd.DataFrame(list(resumo.items()), columns=["Indicador", "Valor"])

    # ExcelWriter = um "caderno" Excel aberto onde escrevemos várias abas.
    with pd.ExcelWriter(caminho, engine="openpyxl") as caderno:
        # index=False = não escrever a numeração de linhas do pandas (0, 1, 2...).
        tabela_resumo.to_excel(caderno, sheet_name="Resumo", index=False)
        vendas_cat.to_excel(caderno, sheet_name="Vendas por categoria", index=False)
        despesas_cat.to_excel(caderno, sheet_name="Despesas por categoria", index=False)
        por_dia.to_excel(caderno, sheet_name="Evolução diária", index=False)
        tabela.to_excel(caderno, sheet_name="Dados brutos", index=False)


# =============================================================================
# ETAPA 4: DEIXAR BONITO E ADICIONAR GRÁFICOS (openpyxl)
# =============================================================================
def formatar_aba(aba):
    """Aplica cabeçalho colorido, formato de dinheiro e largura das colunas."""

    # Linha 1 = cabeçalho. Pintamos de azul com letra branca em negrito.
    for celula in aba[1]:
        celula.font = Font(bold=True, color="FFFFFF")
        celula.fill = PatternFill("solid", fgColor=COR_CABECALHO)
        celula.alignment = Alignment(horizontal="center")

    # Percorre cada coluna para ajustar a largura e o formato.
    for coluna in aba.columns:
        letra = coluna[0].column_letter               # ex.: "A", "B", "C"
        titulo = str(coluna[0].value)                 # texto do cabeçalho

        # Largura = tamanho do maior texto da coluna + uma folga.
        maior = max(len(str(c.value)) if c.value is not None else 0 for c in coluna)
        aba.column_dimensions[letra].width = min(maior + 4, 50)

        # Se o título da coluna fala de R$ ou "valor", formata como dinheiro.
        if "R$" in titulo or titulo.lower() == "valor":
            for celula in coluna[1:]:                 # [1:] = pula o cabeçalho
                celula.number_format = FORMATO_REAIS

        # Se for a coluna de datas, mostra no jeito brasileiro: 01/11/2026.
        if titulo.lower() == "data":
            for celula in coluna[1:]:
                celula.number_format = "DD/MM/YYYY"
            aba.column_dimensions[letra].width = 14

    # "Congela" a primeira linha: ao rolar a planilha, o cabeçalho continua visível.
    aba.freeze_panes = "A2"


def formatar_resumo(aba):
    """A aba Resumo mistura reais, porcentagem e quantidade: tratamos linha a linha."""
    for linha in range(2, aba.max_row + 1):
        indicador = aba.cell(row=linha, column=1).value
        celula_valor = aba.cell(row=linha, column=2)
        if indicador == "Margem de lucro":
            celula_valor.number_format = "0.0%"       # ex.: 23,5%
        elif indicador == "Quantidade de vendas":
            celula_valor.number_format = "0"          # número inteiro
        else:
            celula_valor.number_format = FORMATO_REAIS
    aba.column_dimensions["A"].width = 40
    aba.column_dimensions["B"].width = 20


def adicionar_graficos(caminho):
    """Abre o Excel já salvo, formata as abas e insere os gráficos."""

    # load_workbook = abrir um arquivo Excel existente para editar.
    livro = load_workbook(caminho)

    # Formata todas as abas (exceto o Resumo, que tem regra própria).
    for aba in livro.worksheets:
        formatar_aba(aba)
    formatar_resumo(livro["Resumo"])

    # --- Gráfico 1: barras com vendas por categoria --------------------------
    aba = livro["Vendas por categoria"]
    grafico = BarChart()
    grafico.title = "Vendas por categoria"
    grafico.y_axis.title = "R$"
    # Reference = "aponte para estas células". min_row=1 inclui o título da série.
    valores = Reference(aba, min_col=2, min_row=1, max_row=aba.max_row)
    nomes = Reference(aba, min_col=1, min_row=2, max_row=aba.max_row)
    grafico.add_data(valores, titles_from_data=True)
    grafico.set_categories(nomes)
    grafico.legend = None                 # só uma série: legenda é desnecessária
    aba.add_chart(grafico, "D2")          # "D2" = onde o gráfico aparece

    # --- Gráfico 2: pizza com a divisão das despesas -------------------------
    aba = livro["Despesas por categoria"]
    pizza = PieChart()
    pizza.title = "Para onde foi o dinheiro?"
    valores = Reference(aba, min_col=2, min_row=1, max_row=aba.max_row)
    nomes = Reference(aba, min_col=1, min_row=2, max_row=aba.max_row)
    pizza.add_data(valores, titles_from_data=True)
    pizza.set_categories(nomes)
    aba.add_chart(pizza, "D2")

    # --- Gráfico 3: linhas com vendas x despesas ao longo do mês -------------
    aba = livro["Evolução diária"]
    linhas = LineChart()
    linhas.title = "Vendas x Despesas por dia"
    linhas.y_axis.title = "R$"
    linhas.x_axis.title = "Dia"
    linhas.width, linhas.height = 24, 10  # gráfico mais largo (30 dias cabem melhor)
    valores = Reference(aba, min_col=2, max_col=3, min_row=1, max_row=aba.max_row)
    dias = Reference(aba, min_col=1, min_row=2, max_row=aba.max_row)
    linhas.add_data(valores, titles_from_data=True)
    linhas.set_categories(dias)
    aba.add_chart(linhas, "E2")

    # Salva as mudanças por cima do mesmo arquivo.
    livro.save(caminho)


# =============================================================================
# PROGRAMA PRINCIPAL: junta todas as etapas, na ordem
# =============================================================================
def main():
    # Se a pessoa digitar um caminho no terminal, usamos ele. Senão, o padrão.
    # sys.argv = lista do que foi digitado. Ex.: python relatorio_mensal.py meu.csv
    caminho_csv = Path(sys.argv[1]) if len(sys.argv) > 1 else ARQUIVO_PADRAO

    if not caminho_csv.exists():
        print(f"❌ Arquivo não encontrado: {caminho_csv}")
        print("   Dica: rode primeiro  python gerar_dados.py")
        sys.exit(1)  # encerra o programa avisando que deu erro

    print(f"📂 Lendo dados de: {caminho_csv}")
    tabela = ler_dados(caminho_csv)

    print("🧮 Calculando totais...")
    resumo = calcular_resumo(tabela)
    vendas_cat = agrupar_por_categoria(tabela, "Venda")
    despesas_cat = agrupar_por_categoria(tabela, "Despesa")
    por_dia = agrupar_por_dia(tabela)

    # Nome do relatório baseado no mês dos dados (ex.: relatorio_2026_11.xlsx).
    primeiro_dia = tabela["data"].min()
    nome = f"relatorio_{primeiro_dia.year}_{primeiro_dia.month:02d}.xlsx"
    PASTA_RELATORIOS.mkdir(exist_ok=True)
    caminho_excel = PASTA_RELATORIOS / nome

    print("📝 Escrevendo o Excel...")
    salvar_excel(caminho_excel, resumo, vendas_cat, despesas_cat, por_dia, tabela)

    print("🎨 Formatando e criando gráficos...")
    adicionar_graficos(caminho_excel)

    # Mostra um mini-resumo no terminal também.
    print("\n===== RESUMO DO MÊS =====")
    print(f"Vendas:    R$ {resumo['Total de vendas']:>12,.2f}")
    print(f"Despesas:  R$ {resumo['Total de despesas']:>12,.2f}")
    print(f"Lucro:     R$ {resumo['Lucro (vendas - despesas)']:>12,.2f}")
    print(f"Margem:       {resumo['Margem de lucro']:>12.1%}")
    print(f"\n✅ Relatório salvo em: {caminho_excel}")


if __name__ == "__main__":
    main()
