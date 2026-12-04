# =============================================================================
# gerar_dados.py
# -----------------------------------------------------------------------------
# O QUE ESTE ARQUIVO FAZ?
# Cria os DADOS DE MENTIRA do projeto:
#   1. dados/pedidos_compra.csv -> os PEDIDOS DE COMPRA que a empresa fez aos
#                                  fornecedores (o que foi pedido, quanto e
#                                  por qual preço combinado);
#   2. notas/nfe_*.xml          -> as NOTAS FISCAIS ELETRÔNICAS (NF-e) que os
#                                  fornecedores mandaram junto com a mercadoria.
#
# ANALOGIA: o pedido de compra é a LISTA DE COMPRAS que você entregou ao
# mercado; a nota fiscal é o CUPOM que veio na sacola. Conferir é colocar os
# dois lado a lado e ver se veio o que você pediu, na quantidade e no preço
# combinados.
#
# O QUE É UMA NF-e EM XML?
# No Brasil, toda nota fiscal eletrônica é um arquivo XML: um texto
# organizado em "etiquetas" (tags) que abrem e fecham, uma dentro da outra,
# como caixas dentro de caixas:
#     <prod>
#         <xProd>Caneta azul</xProd>
#         <qCom>50</qCom>
#     </prod>
# Os nomes das etiquetas (xProd, qCom, vUnCom...) seguem o padrão oficial da
# NF-e. Aqui geramos uma versão SIMPLIFICADA, só com os campos que usamos.
#
# IMPORTANTE: tudo é INVENTADO. Empresas, CNPJs, chaves de acesso e produtos
# não existem e as notas NÃO têm validade fiscal (não foram assinadas nem
# autorizadas pela Sefaz).
#
# Algumas notas têm PROBLEMAS DE PROPÓSITO para mostrar como o robô reage:
#   - nfe_003: preço unitário maior que o combinado no pedido;
#   - nfe_004: um produto que NÃO estava no pedido;
#   - nfe_005: quantidade diferente da pedida;
#   - nfe_007: arquivo XML "quebrado" (cortado no meio);
#   - nfe_008: aponta para um pedido que não existe.
# E o pedido PC-2026-0107 fica sem nota (mercadoria ainda não chegou).
#
# COMO RODAR:
#   python gerar_dados.py
# =============================================================================

# csv -> escrever arquivos CSV (tabelas em texto, separadas por vírgula).
import csv

# random -> sortear números (CNPJs e códigos das notas).
import random

# ElementTree -> montar arquivos XML etiqueta por etiqueta.
import xml.etree.ElementTree as ET

# Path -> lidar com caminhos de pastas e arquivos em qualquer sistema.
from pathlib import Path


# -----------------------------------------------------------------------------
# CONFIGURAÇÕES
# -----------------------------------------------------------------------------
PASTA_PROJETO = Path(__file__).parent
ARQUIVO_PEDIDOS = PASTA_PROJETO / "dados" / "pedidos_compra.csv"
PASTA_NOTAS = PASTA_PROJETO / "notas"

# "Endereço" oficial do padrão NF-e. Todo XML de NF-e traz isso no topo.
NAMESPACE_NFE = "http://www.portalfiscal.inf.br/nfe"

# SEMENTE do sorteio: com o mesmo número, o "sorteio" dá SEMPRE o mesmo
# resultado. Assim, quem baixar o projeto vê exatamente os mesmos dados.
random.seed(9)

# A nossa empresa (quem COMPRA e recebe as notas). Inventada.
EMPRESA = "Distribuidora Vila Aurora Ltda"

# Fornecedores inventados.
FORNECEDORES = [
    "Papelaria Vila Aurora Ltda",
    "Aurora Pack Embalagens Ltda",
    "Boa Carga Equipamentos Ltda",
    "Ferragens Ponte Alta Ltda",
    "Brilho Certo Limpeza Ltda",
    "Etiquetas Rápidas do Sul Ltda",
    "Fitas e Lacres Mirante Ltda",
]

# Itens de cada pedido: (código, descrição, unidade, quantidade, preço unitário).
ITENS_PEDIDOS = [
    [("PAP-001", "Papel sulfite A4 (resma 500 fl)", "UN", 40, 27.90),
     ("PAP-014", "Caneta esferográfica azul (cx 50)", "CX", 6, 38.50),
     ("PAP-022", "Pasta suspensa kraft", "UN", 100, 2.35)],
    [("EMB-101", "Caixa de papelão 40x30x30", "UN", 300, 4.80),
     ("EMB-117", "Plástico bolha (rolo 1,3 x 100 m)", "RL", 10, 189.00),
     ("EMB-130", "Saco plástico 60x80 (pct 100)", "PCT", 25, 32.40)],
    [("EQP-201", "Paleteira manual 2.500 kg", "UN", 2, 1890.00),
     ("EQP-215", "Carrinho plataforma 300 kg", "UN", 4, 459.90)],
    [("FER-301", "Fita de arquear (rolo 1.000 m)", "RL", 15, 96.00),
     ("FER-318", "Selo metálico para fita (cx 1.000)", "CX", 8, 64.50),
     ("FER-322", "Estilete profissional", "UN", 30, 11.50)],
    [("LIM-401", "Detergente neutro 5 L", "GL", 20, 24.90),
     ("LIM-405", "Pano multiuso (pct 50)", "PCT", 12, 41.00),
     ("LIM-419", "Saco de lixo 100 L (pct 100)", "PCT", 50, 58.70)],
    [("ETQ-501", "Etiqueta térmica 100x150 (rolo)", "RL", 80, 21.90),
     ("ETQ-509", "Ribbon de cera 110 mm x 74 m", "UN", 20, 18.60)],
    [("FIT-601", "Fita adesiva transparente 48 mm", "UN", 200, 5.90),
     ("FIT-612", "Lacre plástico numerado (pct 100)", "PCT", 10, 47.00)],
]


# =============================================================================
# FUNÇÕES DE APOIO
# =============================================================================
def gerar_cnpj():
    """Sorteia um CNPJ de mentira, com os 2 dígitos verificadores calculados.

    O CNPJ tem 12 números + 2 "dígitos verificadores" (DV), que são uma conta
    feita com os 12 primeiros. Serve para pegar erro de digitação.
    """
    base = [random.randint(0, 9) for _ in range(8)] + [0, 0, 0, 1]   # ...0001 = matriz
    for pesos in ([5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2],
                  [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]):
        resto = sum(n * p for n, p in zip(base, pesos)) % 11
        base.append(0 if resto < 2 else 11 - resto)
    return "".join(str(n) for n in base)


def digito_chave(chave_43):
    """Dígito verificador da chave de acesso (regra oficial: "módulo 11").

    Multiplica os números da direita para a esquerda por 2, 3, ..., 9, 2, 3...
    soma tudo e faz uma conta com o resto da divisão por 11.
    """
    soma = sum(int(numero) * (2 + i % 8) for i, numero in enumerate(reversed(chave_43)))
    resto = soma % 11
    return "0" if resto < 2 else str(11 - resto)


def gerar_chave(cnpj, numero_nota, ano_mes="2611"):
    """Monta a chave de acesso de 44 números, como nas notas de verdade:
    UF(2) + ano/mês(4) + CNPJ(14) + modelo(2) + série(3) + número(9)
    + tipo de emissão(1) + código aleatório(8) + dígito verificador(1)."""
    codigo = f"{random.randint(0, 99_999_999):08d}"
    chave_43 = f"35{ano_mes}{cnpj}55001{numero_nota:09d}1{codigo}"
    return chave_43 + digito_chave(chave_43)


def montar_nota_xml(numero_nota, dia, cnpj, fornecedor, numero_pedido, itens, frete=0.0):
    """Monta o XML de uma NF-e (simplificada) e devolve o TEXTO do arquivo.

    itens = lista de (código, descrição, unidade, quantidade, preço unitário).
    """
    # SubElement(pai, "nome") cria uma etiqueta DENTRO de outra (caixa na caixa).
    raiz = ET.Element("nfeProc", versao="4.00", xmlns=NAMESPACE_NFE)
    nfe = ET.SubElement(raiz, "NFe")
    chave = gerar_chave(cnpj, numero_nota)
    inf = ET.SubElement(nfe, "infNFe", Id="NFe" + chave, versao="4.00")

    # <ide> = identificação da nota (número, série, data de emissão).
    ide = ET.SubElement(inf, "ide")
    ET.SubElement(ide, "mod").text = "55"
    ET.SubElement(ide, "serie").text = "1"
    ET.SubElement(ide, "nNF").text = str(numero_nota)
    ET.SubElement(ide, "dhEmi").text = f"2026-11-{dia:02d}T09:30:00-03:00"

    # <emit> = quem emitiu (o fornecedor). <dest> = quem recebe (nós).
    emit = ET.SubElement(inf, "emit")
    ET.SubElement(emit, "CNPJ").text = cnpj
    ET.SubElement(emit, "xNome").text = fornecedor
    dest = ET.SubElement(inf, "dest")
    ET.SubElement(dest, "CNPJ").text = "99000111000120"     # inventado
    ET.SubElement(dest, "xNome").text = EMPRESA

    # <det> = um item da nota. nItem = número da linha.
    total_produtos = 0.0
    for numero_item, (codigo, descricao, unidade, quantidade, preco) in enumerate(itens, start=1):
        valor_item = round(quantidade * preco, 2)
        total_produtos += valor_item
        det = ET.SubElement(inf, "det", nItem=str(numero_item))
        prod = ET.SubElement(det, "prod")
        ET.SubElement(prod, "cProd").text = codigo
        ET.SubElement(prod, "xProd").text = descricao
        ET.SubElement(prod, "uCom").text = unidade
        # Na NF-e os números usam PONTO como separador decimal.
        ET.SubElement(prod, "qCom").text = f"{quantidade:.4f}"
        ET.SubElement(prod, "vUnCom").text = f"{preco:.4f}"
        ET.SubElement(prod, "vProd").text = f"{valor_item:.2f}"

    # <total> = os totais da nota. vNF = valor que vamos pagar.
    total = ET.SubElement(inf, "total")
    icms_tot = ET.SubElement(total, "ICMSTot")
    ET.SubElement(icms_tot, "vProd").text = f"{total_produtos:.2f}"
    ET.SubElement(icms_tot, "vFrete").text = f"{frete:.2f}"
    ET.SubElement(icms_tot, "vDesc").text = "0.00"
    ET.SubElement(icms_tot, "vNF").text = f"{total_produtos + frete:.2f}"

    # <compra><xPed> = o número do NOSSO pedido de compra, informado pelo fornecedor.
    if numero_pedido:
        compra = ET.SubElement(inf, "compra")
        ET.SubElement(compra, "xPed").text = numero_pedido

    # indent() deixa o texto "arrumadinho", com recuos, fácil de ler.
    ET.indent(raiz, space="  ")
    return '<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(raiz, encoding="unicode") + "\n"


# =============================================================================
# PROGRAMA PRINCIPAL
# =============================================================================
def main():
    ARQUIVO_PEDIDOS.parent.mkdir(exist_ok=True)
    PASTA_NOTAS.mkdir(exist_ok=True)

    # Apaga XMLs antigos para não misturar com os novos.
    for antigo in PASTA_NOTAS.glob("*.xml"):
        antigo.unlink()

    cnpjs = [gerar_cnpj() for _ in FORNECEDORES]

    # --- 1. Pedidos de compra (uma linha por item) ---
    linhas = []
    for indice, itens in enumerate(ITENS_PEDIDOS):
        numero_pedido = f"PC-2026-{101 + indice:04d}"
        for codigo, descricao, unidade, quantidade, preco in itens:
            linhas.append({
                "numero_pedido": numero_pedido,
                "data_pedido": f"2026-11-{3 + indice:02d}",
                "fornecedor": FORNECEDORES[indice],
                "cnpj_fornecedor": cnpjs[indice],
                "codigo_produto": codigo,
                "descricao": descricao,
                "unidade": unidade,
                "quantidade": quantidade,
                "valor_unitario": f"{preco:.2f}",
            })
    with open(ARQUIVO_PEDIDOS, "w", newline="", encoding="utf-8") as arquivo:
        escritor = csv.DictWriter(arquivo, fieldnames=list(linhas[0].keys()))
        escritor.writeheader()
        escritor.writerows(linhas)

    # --- 2. Notas fiscais ---
    # list(...) faz uma CÓPIA de cada lista, para mexer sem estragar o pedido.
    itens_nota = [list(itens) for itens in ITENS_PEDIDOS]

    # Problema 1 (nfe_003): a paleteira veio cobrada mais cara (R$ 1.890 -> R$ 2.050).
    codigo, descricao, unidade, quantidade, _ = itens_nota[2][0]
    itens_nota[2][0] = (codigo, descricao, unidade, quantidade, 2050.00)

    # Problema 2 (nfe_004): um produto que NÃO foi pedido apareceu na nota.
    itens_nota[3].append(("FER-399", "Tesoura industrial 25 cm", "UN", 10, 34.90))

    # Problema 3 (nfe_005): pedimos 50 pacotes de saco de lixo, vieram 60.
    codigo, descricao, unidade, _, preco = itens_nota[4][2]
    itens_nota[4][2] = (codigo, descricao, unidade, 60, preco)

    # (numero_nota, dia, índice do fornecedor, pedido informado na nota, frete)
    notas = [
        (4512, 10, 0, "PC-2026-0101", 0.0),
        (88231, 11, 1, "PC-2026-0102", 85.00),
        (1307, 12, 2, "PC-2026-0103", 0.0),
        (20554, 13, 3, "PC-2026-0104", 0.0),
        (6610, 16, 4, "PC-2026-0105", 0.0),
        (731, 17, 5, "PC-2026-0106", 42.50),
    ]
    for posicao, (numero, dia, indice, pedido, frete) in enumerate(notas, start=1):
        texto = montar_nota_xml(numero, dia, cnpjs[indice], FORNECEDORES[indice],
                                pedido, itens_nota[indice], frete)
        (PASTA_NOTAS / f"nfe_{posicao:03d}.xml").write_text(texto, encoding="utf-8")

    # Problema 4 (nfe_007): XML "quebrado", cortado no meio (download incompleto).
    texto = montar_nota_xml(918, 18, cnpjs[0], FORNECEDORES[0], "PC-2026-0101",
                            [("PAP-001", "Papel sulfite A4 (resma 500 fl)", "UN", 10, 27.90)])
    (PASTA_NOTAS / "nfe_007.xml").write_text(texto[: len(texto) // 2], encoding="utf-8")

    # Problema 5 (nfe_008): a nota cita um pedido que não existe no nosso sistema.
    texto = montar_nota_xml(3349, 19, cnpjs[1], FORNECEDORES[1], "PC-2026-0199",
                            [("EMB-101", "Caixa de papelão 40x30x30", "UN", 150, 4.80)])
    (PASTA_NOTAS / "nfe_008.xml").write_text(texto, encoding="utf-8")

    print(f"✅ {len(linhas)} itens de {len(ITENS_PEDIDOS)} pedidos salvos em "
          f"{ARQUIVO_PEDIDOS.relative_to(PASTA_PROJETO)}")
    print(f"✅ 8 notas fiscais (XML) salvas em {PASTA_NOTAS.relative_to(PASTA_PROJETO)}/")
    print("   Problemas de propósito: preço maior (nfe_003), produto fora do pedido (nfe_004),")
    print("   quantidade diferente (nfe_005), XML quebrado (nfe_007), pedido inexistente (nfe_008)")
    print("   e o pedido PC-2026-0107 ficou sem nota.")


if __name__ == "__main__":
    main()
