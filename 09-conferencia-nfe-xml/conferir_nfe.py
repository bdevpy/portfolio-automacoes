# =============================================================================
# conferir_nfe.py
# -----------------------------------------------------------------------------
# O QUE ESTE ARQUIVO FAZ?
# Lê as NOTAS FISCAIS ELETRÔNICAS (NF-e, arquivos .xml) que os fornecedores
# mandaram e confere cada uma contra o PEDIDO DE COMPRA que a empresa fez:
#   - o pedido citado na nota existe? O fornecedor é o mesmo do pedido?
#   - cada produto da nota estava no pedido?
#   - a quantidade e o preço unitário são os combinados?
#   - as contas da própria nota fecham (itens = total)?
#   - a chave de acesso é válida? A nota não é repetida?
# No fim, mostra o resultado no terminal e salva uma PLANILHA com as notas
# aprovadas, as divergências (e quanto cada uma custa em R$) e os pedidos
# que ainda estão esperando nota.
#
# ANALOGIA: é o conferente do almoxarifado com a prancheta. Chega o caminhão,
# ele pega a nota fiscal, pega a cópia do pedido e vai marcando item por item:
# "pedi 40, veio 40 ✔; combinei R$ 27,90, cobraram R$ 27,90 ✔; isto aqui eu
# não pedi ✘". Este robô faz a mesma coisa, só que com 100 notas em 1 segundo.
#
# O QUE É XML? É um texto organizado em ETIQUETAS (tags) que abrem e fecham,
# umas dentro das outras, como caixas dentro de caixas:
#     <det>                      <- caixa "item da nota"
#       <prod>                   <- caixa "produto", dentro do item
#         <qCom>40.0000</qCom>   <- etiqueta "quantidade" com o valor 40
#       </prod>
#     </det>
# Para ler, usamos o xml.etree.ElementTree, que já vem com o Python: ele
# transforma o texto numa "árvore" de caixas onde podemos procurar etiquetas.
#
# COMO USAR (digite no terminal, dentro da pasta do projeto):
#   python conferir_nfe.py                              -> notas/ x dados/pedidos_compra.csv
#   python conferir_nfe.py --pasta outra_pasta          -> lê os XMLs de outra pasta
#   python conferir_nfe.py --pedidos outro_arquivo.csv  -> usa outro arquivo de pedidos
# =============================================================================

# --- Ferramentas da biblioteca padrão (já vêm com o Python) ---

# argparse -> ler opções digitadas no terminal (como --pasta).
import argparse

# sys -> encerrar o programa com código de erro (sys.exit).
import sys

# ElementTree -> ler arquivos XML. "as ET" é um apelido curto.
import xml.etree.ElementTree as ET

# datetime -> data e hora atuais (para o nome da planilha).
from datetime import datetime

# Path -> lidar com caminhos de pastas e arquivos em qualquer sistema.
from pathlib import Path

# --- Bibliotecas externas (instaladas pelo requirements.txt) ---

# pandas -> ler o CSV de pedidos como TABELA e salvar a planilha Excel.
import pandas as pd

# Ferramentas do openpyxl para deixar a planilha bonita (cores e fontes).
from openpyxl.styles import Alignment, Font, PatternFill


# -----------------------------------------------------------------------------
# CONFIGURAÇÕES
# -----------------------------------------------------------------------------
PASTA_PROJETO = Path(__file__).parent
ARQUIVO_PEDIDOS = PASTA_PROJETO / "dados" / "pedidos_compra.csv"
PASTA_NOTAS = PASTA_PROJETO / "notas"
PASTA_SAIDA = PASTA_PROJETO / "saida"

# Diferença de até 1 centavo é "arredondamento", não erro.
TOLERANCIA_REAIS = 0.01

# Situações possíveis de uma nota (com emoji para bater o olho).
APROVADA = "✅ Aprovada"
DIVERGENTE = "⚠️ Divergente"
NAO_CONFERIDA = "❌ Não conferida"

# Cores da planilha (código hexadecimal de cor, como no Excel).
COR_CABECALHO = "1F4E78"      # azul escuro
COR_VERDE = "C6EFCE"
COR_AMARELO = "FFEB9C"
COR_VERMELHO = "FFC7CE"


# =============================================================================
# ERROS "DO NEGÓCIO"
# =============================================================================
# ErroDados  -> problema que IMPEDE o robô de trabalhar (ex.: sem pedidos).
# ErroNota   -> problema numa nota só: o robô anota e PASSA PARA A PRÓXIMA.
#               (Analogia: uma nota rasgada não faz o conferente ir embora;
#               ele separa essa e continua com as outras.)
class ErroDados(Exception):
    """Problema nos arquivos de entrada (a mensagem explica o que fazer)."""


class ErroNota(Exception):
    """Problema que impede de ler UMA nota fiscal."""


# =============================================================================
# PASSO 1: LER OS PEDIDOS DE COMPRA
# =============================================================================
def converter_numero(texto):
    """Transforma texto em número. Aceita vírgula ou ponto ("12,5" ou "12.5").
    Devolve None se não for um número."""
    texto = str(texto).strip().replace(",", ".")
    try:
        return float(texto)
    except ValueError:
        return None


def ler_pedidos(caminho):
    """Lê o CSV de pedidos (uma linha por item) e confere os números."""
    caminho = Path(caminho)
    if not caminho.exists():
        raise ErroDados(
            f"Arquivo de pedidos não encontrado: {caminho}\n"
            "   Rode primeiro: python gerar_dados.py"
        )

    # dtype=str -> lê TUDO como texto; nós mesmos conferimos cada número.
    # keep_default_na=False -> célula vazia vira "" (e não NaN).
    try:
        tabela = pd.read_csv(caminho, dtype=str, keep_default_na=False, encoding="utf-8-sig")
    except (pd.errors.ParserError, UnicodeDecodeError) as erro:
        # ParserError = CSV "torto" (aspas sem fechar, colunas a mais...).
        # UnicodeDecodeError = arquivo salvo em outra codificação (ex.: ANSI do Excel).
        raise ErroDados(
            f"Não consegui ler {caminho.name}: o arquivo parece estar com defeito.\n"
            f"   Detalhe técnico: {erro}\n"
            "   Dica: no Excel, salve como 'CSV UTF-8 (separado por vírgulas)'."
        )

    colunas = ["numero_pedido", "fornecedor", "cnpj_fornecedor", "codigo_produto",
               "descricao", "quantidade", "valor_unitario"]
    faltando = set(colunas) - set(tabela.columns)      # "o que falta?" com conjuntos
    if faltando:
        raise ErroDados(
            f"O arquivo {caminho.name} não tem as colunas: {', '.join(sorted(faltando))}\n"
            f"   Colunas esperadas: {', '.join(colunas)}"
        )

    # Confere os números linha por linha. start=2 porque a linha 1 é o cabeçalho.
    for numero_linha, linha in enumerate(tabela.itertuples(), start=2):
        for coluna in ("quantidade", "valor_unitario"):
            valor = converter_numero(getattr(linha, coluna))
            if valor is None or valor < 0:
                raise ErroDados(
                    f"{caminho.name}, linha {numero_linha}: '{coluna}' = "
                    f"'{getattr(linha, coluna)}' não é um número válido."
                )

    # Agora que sabemos que estão certos, transformamos as colunas em números.
    # .map() aplica a função em cada célula da coluna.
    tabela["quantidade"] = tabela["quantidade"].map(converter_numero)
    tabela["valor_unitario"] = tabela["valor_unitario"].map(converter_numero)
    # O CNPJ só com números (tira pontos, barras e traços, se alguém digitou).
    tabela["cnpj_fornecedor"] = tabela["cnpj_fornecedor"].map(so_numeros)

    if tabela.empty:
        raise ErroDados(f"O arquivo {caminho.name} não tem nenhum pedido.")
    return tabela


def so_numeros(texto):
    """'12.345.678/0001-90' -> '12345678000190'."""
    return "".join(caractere for caractere in str(texto) if caractere.isdigit())


# =============================================================================
# PASSO 2: LER UMA NOTA FISCAL (XML)
# =============================================================================
def tirar_namespace(raiz):
    """Tira o "sobrenome" das etiquetas.

    Toda NF-e diz no topo: xmlns="http://www.portalfiscal.inf.br/nfe". Por
    causa disso, o ElementTree chama a etiqueta <nNF> de
    "{http://www.portalfiscal.inf.br/nfe}nNF" (nome + sobrenome enorme).
    Aqui cortamos tudo até o "}" para poder procurar só por "nNF".
    """
    for elemento in raiz.iter():               # iter() = passa por TODAS as etiquetas
        elemento.tag = elemento.tag.split("}")[-1]


def pegar_texto(elemento, caminho, obrigatorio=True):
    """Procura uma etiqueta e devolve o texto de dentro dela.

    caminho usa barras, como pastas: "ide/nNF" = etiqueta nNF dentro de ide.
    Se for obrigatória e não existir, a nota não pode ser conferida.
    """
    achado = elemento.find(caminho)              # find() = "ache a primeira caixa assim"
    if achado is None or achado.text is None or achado.text.strip() == "":
        if obrigatorio:
            raise ErroNota(f"campo obrigatório <{caminho}> não encontrado")
        return ""
    return achado.text.strip()


def pegar_numero(elemento, caminho, obrigatorio=True):
    """Igual ao pegar_texto, mas já devolve um número (float)."""
    texto = pegar_texto(elemento, caminho, obrigatorio)
    if texto == "":
        return 0.0                                # campo opcional ausente vale zero
    valor = converter_numero(texto)
    if valor is None:
        raise ErroNota(f"campo <{caminho}> tem '{texto}', que não é número")
    return valor


def digito_chave_valido(chave):
    """Confere o último número da chave de acesso (regra oficial "módulo 11").

    A chave tem 44 números. O último é calculado a partir dos outros 43:
    se alguém digitou ou alterou um número, a conta não bate.
    (É a mesma ideia do dígito do CPF ou do código de barras de boleto.)
    """
    if len(chave) != 44 or not chave.isdigit():
        return False
    # Da direita para a esquerda, multiplica por 2, 3, 4, ..., 9, 2, 3...
    # i % 8 dá 0, 1, ..., 7, 0, 1...; somando 2 vira 2, 3, ..., 9, 2, 3...
    soma = sum(int(numero) * (2 + i % 8) for i, numero in enumerate(reversed(chave[:43])))
    resto = soma % 11
    digito = 0 if resto < 2 else 11 - resto
    return str(digito) == chave[43]


def ler_nota(caminho):
    """Lê um XML de NF-e e devolve um DICIONÁRIO com o que interessa.

    Se o arquivo estiver quebrado ou faltar um campo obrigatório, levanta
    ErroNota com o motivo (e o programa segue para a próxima nota).
    """
    try:
        # parse() lê o arquivo e monta a "árvore de caixas".
        arvore = ET.parse(caminho)
    except ET.ParseError as erro:
        # erro.position = (linha, coluna) onde o XML deixou de fazer sentido.
        linha, coluna = erro.position
        raise ErroNota(f"XML ilegível (arquivo quebrado perto da linha {linha}, coluna {coluna})")

    raiz = arvore.getroot()
    tirar_namespace(raiz)

    # ".//infNFe" = procure infNFe em QUALQUER nível (as // significam "em qualquer lugar").
    # Assim funciona tanto com <nfeProc><NFe><infNFe> quanto com <NFe><infNFe>.
    inf = raiz if raiz.tag == "infNFe" else raiz.find(".//infNFe")
    if inf is None:
        raise ErroNota("não parece uma NF-e (etiqueta <infNFe> não encontrada)")

    # A chave fica no atributo Id: "NFe" + 44 números. .get() lê um ATRIBUTO
    # (informação escrita dentro da própria etiqueta, como Id="...").
    chave = inf.get("Id", "").replace("NFe", "")

    nota = {
        "arquivo": Path(caminho).name,
        "chave": chave,
        "numero": pegar_texto(inf, "ide/nNF"),
        "emissao": pegar_texto(inf, "ide/dhEmi", obrigatorio=False)[:10],   # só a data
        "cnpj_emitente": so_numeros(pegar_texto(inf, "emit/CNPJ")),
        "emitente": pegar_texto(inf, "emit/xNome"),
        # O fornecedor informa o NOSSO número de pedido em <compra><xPed>.
        "pedido": pegar_texto(inf, "compra/xPed", obrigatorio=False),
        "total_produtos": pegar_numero(inf, "total/ICMSTot/vProd"),
        "frete": pegar_numero(inf, "total/ICMSTot/vFrete", obrigatorio=False),
        "desconto": pegar_numero(inf, "total/ICMSTot/vDesc", obrigatorio=False),
        "total_nota": pegar_numero(inf, "total/ICMSTot/vNF"),
        "itens": [],
    }

    # findall() = "ache TODAS as caixas assim" (devolve uma lista).
    for det in inf.findall("det"):
        prod = det.find("prod")
        if prod is None:
            raise ErroNota(f"item {det.get('nItem', '?')} sem a etiqueta <prod>")
        nota["itens"].append({
            "codigo": pegar_texto(prod, "cProd"),
            "descricao": pegar_texto(prod, "xProd"),
            "quantidade": pegar_numero(prod, "qCom"),
            "valor_unitario": pegar_numero(prod, "vUnCom"),
            "valor_total": pegar_numero(prod, "vProd"),
        })

    if not nota["itens"]:
        raise ErroNota("a nota não tem nenhum item (<det>)")
    return nota


# =============================================================================
# PASSO 3: CONFERIR A NOTA CONTRA O PEDIDO
# =============================================================================
def diferente(valor_a, valor_b):
    """True se os dois valores diferem mais que a tolerância (1 centavo)."""
    return abs(valor_a - valor_b) > TOLERANCIA_REAIS


def conferir_nota(nota, pedidos, chaves_vistas):
    """Compara a nota com o pedido. Devolve (situação, itens comparados, divergências).

    Cada divergência é um dicionário com o tipo, o detalhe e o IMPACTO em R$
    (quanto a empresa pagaria a mais, se ninguém percebesse).
    """
    divergencias = []
    itens = []

    def anotar(tipo, detalhe, impacto=0.0):
        """Função "de bolso" (dentro da outra) só para não repetir o mesmo código."""
        divergencias.append({"Tipo": tipo, "Detalhe": detalhe, "Impacto (R$)": round(impacto, 2)})

    # --- a) A nota é repetida? (o fornecedor mandou o mesmo XML duas vezes) ---
    if nota["chave"] in chaves_vistas:
        anotar("Nota duplicada", f"mesma chave de acesso de {chaves_vistas[nota['chave']]}",
               nota["total_nota"])
        return NAO_CONFERIDA, itens, divergencias
    chaves_vistas[nota["chave"]] = nota["arquivo"]

    # --- b) A chave de acesso é válida? ---
    if not digito_chave_valido(nota["chave"]):
        anotar("Chave de acesso inválida", f"'{nota['chave']}' não passa no dígito verificador")

    # --- c) As contas da própria nota fecham? ---
    soma_itens = sum(item["valor_total"] for item in nota["itens"])
    if diferente(soma_itens, nota["total_produtos"]):
        anotar("Total dos produtos não fecha",
               f"soma dos itens {reais(soma_itens)} ≠ total dos produtos {reais(nota['total_produtos'])}",
               nota["total_produtos"] - soma_itens)
    total_esperado = nota["total_produtos"] + nota["frete"] - nota["desconto"]
    if diferente(total_esperado, nota["total_nota"]):
        anotar("Total da nota não fecha",
               f"produtos + frete − desconto = {reais(total_esperado)} ≠ total {reais(nota['total_nota'])}",
               nota["total_nota"] - total_esperado)

    # --- d) O pedido existe? ---
    if nota["pedido"] == "":
        anotar("Sem pedido", "a nota não informa o número do pedido de compra (<xPed>)")
        return NAO_CONFERIDA, itens, divergencias

    # Filtra a tabela: só as linhas daquele pedido (como o filtro do Excel).
    itens_pedido = pedidos[pedidos["numero_pedido"] == nota["pedido"]]
    if itens_pedido.empty:
        anotar("Pedido não encontrado",
               f"a nota cita o pedido {nota['pedido']}, que não existe no arquivo de pedidos",
               nota["total_nota"])
        return NAO_CONFERIDA, itens, divergencias

    # --- e) O fornecedor é o mesmo do pedido? ---
    cnpj_pedido = itens_pedido["cnpj_fornecedor"].iloc[0]     # iloc[0] = primeira linha
    if nota["cnpj_emitente"] != cnpj_pedido:
        anotar("Fornecedor diferente",
               f"nota emitida pelo CNPJ {formatar_cnpj(nota['cnpj_emitente'])}, "
               f"mas o pedido é do CNPJ {formatar_cnpj(cnpj_pedido)}")

    # --- f) Item por item ---
    # Transforma o pedido num dicionário {código: linha}, para achar rápido.
    # (Analogia: em vez de folhear o pedido todo, ir direto pelo índice.)
    pedido_por_codigo = {linha["codigo_produto"]: linha for _, linha in itens_pedido.iterrows()}

    for item in nota["itens"]:
        linha_pedido = pedido_por_codigo.get(item["codigo"])   # .get() devolve None se não achar
        comparacao = {
            "Código": item["codigo"],
            "Descrição": item["descricao"],
            "Qtd pedida": None,
            "Qtd na nota": item["quantidade"],
            "Preço pedido (R$)": None,
            "Preço na nota (R$)": item["valor_unitario"],
            "Valor na nota (R$)": item["valor_total"],
            "Situação": "OK",
        }

        if linha_pedido is None:
            comparacao["Situação"] = "Fora do pedido"
            anotar("Produto fora do pedido",
                   f"{item['codigo']} {item['descricao']} ({numero_br(item['quantidade'])} × "
                   f"{reais(item['valor_unitario'])}) não foi pedido",
                   item["valor_total"])
            itens.append(comparacao)
            continue                                  # vai para o próximo item

        qtd_pedida = linha_pedido["quantidade"]
        preco_pedido = linha_pedido["valor_unitario"]
        comparacao["Qtd pedida"] = qtd_pedida
        comparacao["Preço pedido (R$)"] = preco_pedido
        problemas_item = []

        if diferente(item["valor_unitario"], preco_pedido):
            problemas_item.append("Preço divergente")
            anotar("Preço divergente",
                   f"{item['codigo']} {item['descricao']}: combinado {reais(preco_pedido)}, "
                   f"cobrado {reais(item['valor_unitario'])} (× {numero_br(item['quantidade'])})",
                   (item["valor_unitario"] - preco_pedido) * item["quantidade"])

        if diferente(item["quantidade"], qtd_pedida):
            problemas_item.append("Quantidade divergente")
            anotar("Quantidade divergente",
                   f"{item['codigo']} {item['descricao']}: pedido {numero_br(qtd_pedida)}, "
                   f"faturado {numero_br(item['quantidade'])}",
                   (item["quantidade"] - qtd_pedida) * preco_pedido)

        if problemas_item:
            comparacao["Situação"] = " + ".join(problemas_item)
        itens.append(comparacao)

    # --- g) Algum item do pedido não veio na nota? (pode ser entrega parcial) ---
    codigos_nota = {item["codigo"] for item in nota["itens"]}          # conjunto (set)
    for codigo, linha_pedido in pedido_por_codigo.items():
        if codigo not in codigos_nota:
            itens.append({
                "Código": codigo,
                "Descrição": linha_pedido["descricao"],
                "Qtd pedida": linha_pedido["quantidade"],
                "Qtd na nota": 0,
                "Preço pedido (R$)": linha_pedido["valor_unitario"],
                "Preço na nota (R$)": None,
                "Valor na nota (R$)": 0,
                "Situação": "Não veio na nota",
            })
            anotar("Item não faturado",
                   f"{codigo} {linha_pedido['descricao']} estava no pedido e não veio na nota")

    situacao = DIVERGENTE if divergencias else APROVADA
    return situacao, itens, divergencias


# =============================================================================
# PASSO 4: FORMATAR E SALVAR
# =============================================================================
def reais(valor):
    """Formata no padrão brasileiro: 1234.5 -> 'R$ 1.234,50'."""
    texto = f"{valor:,.2f}"                                   # '1,234.50'
    return "R$ " + texto.replace(",", "X").replace(".", ",").replace("X", ".")


def numero_br(valor):
    """40.0 -> '40'; 2.5 -> '2,5' (sem casas decimais à toa, vírgula decimal)."""
    return f"{valor:g}".replace(".", ",")


def formatar_cnpj(cnpj):
    """'12345678000190' -> '12.345.678/0001-90'."""
    if len(cnpj) != 14:
        return cnpj
    return f"{cnpj[:2]}.{cnpj[2:5]}.{cnpj[5:8]}/{cnpj[8:12]}-{cnpj[12:]}"


def formatar_aba(aba):
    """Cabeçalho azul com letra branca, colunas na largura certa, topo congelado."""
    for celula in aba[1]:
        celula.font = Font(bold=True, color="FFFFFF")
        celula.fill = PatternFill("solid", fgColor=COR_CABECALHO)
        celula.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    for coluna in aba.columns:
        maior = max(len(str(c.value)) if c.value is not None else 0 for c in coluna)
        aba.column_dimensions[coluna[0].column_letter].width = max(12, min(maior + 2, 70))
        # Colunas de dinheiro ganham o formato "R$ 1.234,50" no Excel.
        if "R$" in str(coluna[0].value):
            for celula in coluna[1:]:
                celula.number_format = '"R$" #,##0.00'
    aba.freeze_panes = "A2"   # o cabeçalho fica parado ao rolar a planilha


def pintar_linhas(aba, coluna_situacao):
    """Pinta cada linha conforme a situação: verde OK, amarelo divergência, vermelho erro."""
    # Descobre em que coluna (A, B, C...) está a "Situação".
    indice = [c.value for c in aba[1]].index(coluna_situacao)
    for linha in aba.iter_rows(min_row=2):
        texto = str(linha[indice].value)
        if texto.startswith("✅") or texto in ("OK", "Faturado"):
            cor = COR_VERDE
        elif texto.startswith("❌") or texto == "Fora do pedido":
            cor = COR_VERMELHO
        else:
            cor = COR_AMARELO
        for celula in linha:
            celula.fill = PatternFill("solid", fgColor=cor)


def salvar_planilha(caminho, abas):
    """Grava uma aba por tabela e aplica as cores."""
    try:
        with pd.ExcelWriter(caminho, engine="openpyxl") as escritor:
            for nome, (tabela, coluna_situacao) in abas.items():
                tabela.to_excel(escritor, sheet_name=nome, index=False)
                aba = escritor.sheets[nome]
                formatar_aba(aba)
                if coluna_situacao and not tabela.empty:
                    pintar_linhas(aba, coluna_situacao)
    except PermissionError:
        # Acontece no Windows quando a planilha está aberta no Excel.
        raise ErroDados(f"Não consegui salvar {caminho.name}. Ela está aberta no Excel? "
                        "Feche e rode de novo.")


# =============================================================================
# PROGRAMA PRINCIPAL
# =============================================================================
def main():
    parser = argparse.ArgumentParser(description="Confere NF-e (XML) contra os pedidos de compra.")
    parser.add_argument("--pasta", default=PASTA_NOTAS, help="pasta com os arquivos .xml")
    parser.add_argument("--pedidos", default=ARQUIVO_PEDIDOS, help="CSV com os pedidos de compra")
    argumentos = parser.parse_args()

    print("=" * 70)
    print("🧾  CONFERÊNCIA DE NF-e: notas fiscais (XML) x pedidos de compra")
    print("=" * 70)

    # --- 1. Pedidos ---
    pedidos = ler_pedidos(argumentos.pedidos)
    print(f"Pedidos lidos: {pedidos['numero_pedido'].nunique()} "      # nunique = quantos diferentes
          f"({len(pedidos)} itens)")

    # --- 2. Notas ---
    pasta = Path(argumentos.pasta)
    if not pasta.is_dir():
        raise ErroDados(f"Pasta de notas não encontrada: {pasta}\n"
                        "   Rode primeiro: python gerar_dados.py")
    # sorted() = em ordem alfabética; glob("*.xml") = todos os arquivos que terminam em .xml
    arquivos = sorted(pasta.glob("*.xml"))
    if not arquivos:
        raise ErroDados(f"Nenhum arquivo .xml na pasta {pasta}.")
    print(f"Notas encontradas: {len(arquivos)} arquivos XML\n")
    # Largura da coluna "arquivo" no terminal = tamanho do maior nome (para alinhar).
    largura = max(len(arquivo.name) for arquivo in arquivos)

    resumo, todos_itens, todas_divergencias = [], [], []
    chaves_vistas = {}                     # chave de acesso -> arquivo (para achar repetidas)

    for caminho in arquivos:
        try:
            nota = ler_nota(caminho)
        except ErroNota as erro:
            # Nota que nem deu para ler: anota e segue para a próxima.
            print(f"  ❌ {caminho.name:<{largura}}  {erro}")
            resumo.append({"Arquivo": caminho.name, "Situação": NAO_CONFERIDA, "Observação": str(erro)})
            todas_divergencias.append({"Arquivo": caminho.name, "Nota": "", "Pedido": "",
                                       "Tipo": "XML ilegível", "Detalhe": str(erro), "Impacto (R$)": 0.0})
            continue

        situacao, itens, divergencias = conferir_nota(nota, pedidos, chaves_vistas)
        impacto = sum(d["Impacto (R$)"] for d in divergencias)

        # split(" ", 1) separa o emoji do texto: "✅ Aprovada" -> ["✅", "Aprovada"].
        icone, texto_situacao = situacao.split(" ", 1)
        print(f"  {icone} {nota['arquivo']:<{largura}}  NF {nota['numero']:>6}  "
              f"{nota['pedido'] or '(sem pedido)':<13} {reais(nota['total_nota']):>13}  "
              f"{texto_situacao}")
        for divergencia in divergencias:
            print(f"       - {divergencia['Tipo']}: {divergencia['Detalhe']}")

        resumo.append({
            "Arquivo": nota["arquivo"],
            "Nº NF": nota["numero"],
            "Emissão": nota["emissao"],
            "Fornecedor": nota["emitente"],
            "CNPJ": formatar_cnpj(nota["cnpj_emitente"]),
            "Pedido": nota["pedido"],
            "Total da nota (R$)": nota["total_nota"],
            "Divergências": len(divergencias),
            "Impacto (R$)": round(impacto, 2),
            "Situação": situacao,
            "Chave de acesso": nota["chave"],
        })
        for item in itens:
            todos_itens.append({"Arquivo": nota["arquivo"], "Nº NF": nota["numero"],
                                "Pedido": nota["pedido"], **item})     # ** = "junta os dicionários"
        for divergencia in divergencias:
            todas_divergencias.append({"Arquivo": nota["arquivo"], "Nota": nota["numero"],
                                       "Pedido": nota["pedido"], **divergencia})

    # --- 3. Pedidos que ainda não receberam nota ---
    pedidos_com_nota = {}
    for linha in resumo:
        if linha.get("Pedido") and linha["Situação"] != NAO_CONFERIDA:
            pedidos_com_nota.setdefault(linha["Pedido"], []).append(linha["Nº NF"])
    situacao_pedidos = []
    # groupby() junta as linhas de cada pedido (como "subtotal" do Excel).
    for numero_pedido, grupo in pedidos.groupby("numero_pedido"):
        notas = pedidos_com_nota.get(numero_pedido, [])
        situacao_pedidos.append({
            "Pedido": numero_pedido,
            "Fornecedor": grupo["fornecedor"].iloc[0],
            "Itens": len(grupo),
            "Valor do pedido (R$)": round((grupo["quantidade"] * grupo["valor_unitario"]).sum(), 2),
            "Nota(s)": ", ".join(notas),
            "Situação": "Faturado" if notas else "Aguardando nota",
        })

    # --- 4. Números finais ---
    tabela_resumo = pd.DataFrame(resumo, columns=[
        "Arquivo", "Nº NF", "Emissão", "Fornecedor", "CNPJ", "Pedido", "Total da nota (R$)",
        "Divergências", "Impacto (R$)", "Situação", "Observação", "Chave de acesso"])
    contagem = tabela_resumo["Situação"].value_counts()          # quantas de cada situação
    aprovadas = contagem.get(APROVADA, 0)
    divergentes = contagem.get(DIVERGENTE, 0)
    nao_conferidas = contagem.get(NAO_CONFERIDA, 0)
    tabela_divergencias = pd.DataFrame(
        todas_divergencias, columns=["Arquivo", "Nota", "Pedido", "Tipo", "Detalhe", "Impacto (R$)"])
    # "Cobrado a mais" = só os impactos POSITIVOS das notas que conseguimos conferir
    # (nota de pedido inexistente vai inteira para análise, não é "a mais").
    a_mais = tabela_divergencias[
        tabela_divergencias["Tipo"].isin(["Preço divergente", "Quantidade divergente",
                                          "Produto fora do pedido", "Total dos produtos não fecha",
                                          "Total da nota não fecha"])
        & (tabela_divergencias["Impacto (R$)"] > 0)
    ]["Impacto (R$)"].sum()
    aguardando = [p["Pedido"] for p in situacao_pedidos if p["Situação"] == "Aguardando nota"]

    print("\nResultado:")
    print(f"   ✅ {aprovadas} aprovadas   ⚠️ {divergentes} com divergência   "
          f"❌ {nao_conferidas} não conferidas")
    print(f"   💰 Cobrado a mais nas notas divergentes: {reais(a_mais)} "
          "(segure o pagamento e fale com o fornecedor)")
    if aguardando:
        print(f"   📦 Pedidos aguardando nota: {', '.join(aguardando)}")

    # --- 5. Salvar ---
    PASTA_SAIDA.mkdir(exist_ok=True)
    carimbo = datetime.now().strftime("%Y-%m-%d_%H%M")
    arquivo_planilha = PASTA_SAIDA / f"conferencia_nfe_{carimbo}.xlsx"
    salvar_planilha(arquivo_planilha, {
        # nome da aba: (tabela, coluna usada para pintar as linhas)
        "Resumo das notas": (tabela_resumo, "Situação"),
        "Itens conferidos": (pd.DataFrame(todos_itens), "Situação"),
        "Divergências": (tabela_divergencias, None),
        "Pedidos": (pd.DataFrame(situacao_pedidos), "Situação"),
    })
    print(f"\n📊 Planilha: {arquivo_planilha.relative_to(PASTA_PROJETO)}")


if __name__ == "__main__":
    # Erros "esperados" viram uma mensagem amigável, sem aquele texto técnico
    # enorme (traceback) que assusta quem não é programador.
    try:
        main()
    except ErroDados as erro:
        print(f"\n❌ {erro}")
        sys.exit(1)
