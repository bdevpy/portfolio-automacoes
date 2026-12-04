# =============================================================================
# gerar_documentos.py
# -----------------------------------------------------------------------------
# O QUE ESTE ARQUIVO FAZ?
# Lê a planilha dados/clientes.csv e, para CADA linha, preenche um modelo de
# documento (contrato, recibo ou declaração) com os dados daquele cliente.
# Cada documento é salvo em DOIS formatos:
#   - Word (.docx) -> para quem ainda quer editar algo à mão;
#   - PDF  (.pdf)  -> a versão final, pronta para enviar ou imprimir.
# Linhas com problema (campo vazio, modelo que não existe, valor errado) NÃO
# travam o programa: são anotadas e aparecem no resumo do final.
#
# ANALOGIA: pense numa mala direta de papelaria.
#   - O MODELO é um formulário com espaços em branco: "Recebemos de ______".
#   - A PLANILHA é a lista de quem vai receber cada formulário.
#   - O script é o funcionário que pega um formulário em branco, copia os
#     dados de um cliente nos espaços, tira uma cópia em Word e outra em PDF,
#     e passa para o próximo cliente.
#   - Se faltar uma informação (o CNPJ, por exemplo), ele NÃO inventa:
#     separa o pedido e anota "faltou o CNPJ" na lista de pendências.
#
# COMO RODAR:
#   python gerar_dados.py        (cria a planilha fictícia, só na primeira vez)
#   python gerar_documentos.py   (gera os documentos)
# =============================================================================

# --- Ferramentas da biblioteca padrão (já vêm com o Python) ---

# csv -> lê a planilha de clientes e grava o resumo.
import csv

# sys -> encerrar o programa com uma mensagem quando algo ESSENCIAL falta
# (por exemplo, a planilha inteira não existe).
import sys

# unicodedata -> ajuda a tirar acentos dos nomes de arquivo ("ç" vira "c").
import unicodedata

# re -> "expressões regulares": descrever PADRÕES de texto, como
# "dois dígitos, ponto, três dígitos..." (o formato do CNPJ).
import re

# datetime -> pegar a data de hoje (para o documento e o nome do resumo).
from datetime import datetime

# Path -> lidar com caminhos de pastas e arquivos em qualquer sistema.
from pathlib import Path

# Template -> o "formulário com espaços em branco". No modelo, cada espaço
# é marcado com $ (ex.: $cliente). O Template troca $cliente pelo nome real.
from string import Template

# escape -> no PDF, os símbolos & < > têm significado especial. O escape
# troca esses símbolos por versões "seguras" antes de escrever.
from xml.sax.saxutils import escape

# --- Bibliotecas externas (instaladas pelo requirements.txt) ---

# python-docx -> cria arquivos do Word (.docx) pelo Python.
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH   # alinhamento (centro, justificado)
from docx.shared import Pt                       # tamanho de letra em pontos

# reportlab -> cria arquivos PDF pelo Python.
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY   # alinhamentos
from reportlab.lib.pagesizes import A4                  # tamanho da folha
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm                      # medidas em centímetros
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer


# -----------------------------------------------------------------------------
# CONFIGURAÇÕES (se quiser mudar pastas, é só aqui)
# -----------------------------------------------------------------------------
PASTA_PROJETO = Path(__file__).parent
ARQUIVO_CSV = PASTA_PROJETO / "dados" / "clientes.csv"   # a lista de pedidos
PASTA_MODELOS = PASTA_PROJETO / "modelos"                # os formulários
PASTA_SAIDA = PASTA_PROJETO / "saida"                    # onde tudo é salvo
PASTA_WORD = PASTA_SAIDA / "word"
PASTA_PDF = PASTA_SAIDA / "pdf"

# Os meses por extenso, para escrever "4 de dezembro de 2026".
# A posição 0 fica vazia para que o mês 1 caia em "janeiro", o 2 em
# "fevereiro" e assim por diante.
MESES = ["", "janeiro", "fevereiro", "março", "abril", "maio", "junho",
         "julho", "agosto", "setembro", "outubro", "novembro", "dezembro"]

# Padrão do CNPJ: 2 dígitos . 3 dígitos . 3 dígitos / 4 dígitos - 2 dígitos.
# \d = um dígito; {3} = exatamente 3 vezes; \. e \/ = ponto e barra de verdade.
PADRAO_CNPJ = re.compile(r"\d{2}\.\d{3}\.\d{3}/\d{4}-\d{2}")


# -----------------------------------------------------------------------------
# ERRO PERSONALIZADO
# -----------------------------------------------------------------------------
class ProblemaNoDocumento(Exception):
    """Um erro "com nome próprio" para problemas que NÓS detectamos.

    Analogia: em vez de só dizer "deu ruim", o funcionário preenche uma
    ficha de pendência com o motivo exato ("faltou o CNPJ").
    """


# -----------------------------------------------------------------------------
# FUNÇÕES DE FORMATAÇÃO (deixam os dados "com cara de documento")
# -----------------------------------------------------------------------------
def formatar_moeda(texto):
    """Transforma "1850.00" em "R$ 1.850,00" (o jeito brasileiro).

    Se o texto não for um número (ex.: "mil reais"), avisa com um erro claro.
    """
    try:
        # float() converte texto em número com casas decimais.
        valor = float(texto)
    except ValueError:
        raise ProblemaNoDocumento(f"valor inválido: '{texto}' não é um número (use 1850.00)")

    # f"{valor:,.2f}" escreve no padrão americano: 1,850.00
    # (vírgula separa milhar, ponto separa centavos, sempre 2 casas).
    americano = f"{valor:,.2f}"

    # Agora trocamos os símbolos de lugar, como numa "dança das cadeiras":
    #   1) vírgula vira X (cadeira temporária) -> 1X850.00
    #   2) ponto vira vírgula                  -> 1X850,00
    #   3) X vira ponto                        -> 1.850,00
    brasileiro = americano.replace(",", "X").replace(".", ",").replace("X", ".")
    return f"R$ {brasileiro}"


def data_por_extenso(data):
    """Transforma a data 04/12/2026 em "4 de dezembro de 2026"."""
    return f"{data.day} de {MESES[data.month]} de {data.year}"


def nome_para_arquivo(texto):
    """Deixa um texto seguro para nome de arquivo.

    "Alfa Comércio de Alimentos Ltda." -> "alfa_comercio_de_alimentos_ltda"
    """
    # NFKD "separa" a letra do acento (ç vira c + ¸), e o encode("ascii",
    # "ignore") joga fora o que não é letra simples (os acentos soltos).
    sem_acento = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    # Tudo que NÃO for letra ou número ([^a-z0-9]+) vira um único "_".
    limpo = re.sub(r"[^a-z0-9]+", "_", sem_acento.lower())
    # strip("_") tira o "_" que sobrar nas pontas.
    return limpo.strip("_")


# -----------------------------------------------------------------------------
# FUNÇÕES DE LEITURA
# -----------------------------------------------------------------------------
def ler_pedidos():
    """Lê a planilha e devolve uma LISTA de pedidos (um dicionário por linha)."""
    if not ARQUIVO_CSV.exists():
        # Sem planilha não há o que fazer: encerra com uma instrução clara.
        sys.exit(
            f"ERRO: a planilha {ARQUIVO_CSV.relative_to(PASTA_PROJETO)} não existe.\n"
            "Rode primeiro: python gerar_dados.py"
        )

    with open(ARQUIVO_CSV, encoding="utf-8-sig", newline="") as arquivo:
        # DictReader lê cada linha como um DICIONÁRIO: {"cliente": "Alfa...",
        # "cnpj": "12.345...", ...}. A primeira linha vira as "etiquetas".
        leitor = csv.DictReader(arquivo, delimiter=";")
        return list(leitor)


def carregar_modelo(tipo, modelos_ja_lidos):
    """Devolve o texto do modelo do tipo pedido (contrato, recibo...).

    modelos_ja_lidos é uma "gaveta": se o modelo já foi aberto antes,
    pegamos da gaveta em vez de ler o arquivo de novo.
    """
    if tipo in modelos_ja_lidos:
        return modelos_ja_lidos[tipo]

    caminho = PASTA_MODELOS / f"{tipo}.txt"
    if not caminho.exists():
        # Lista os modelos que EXISTEM, para a mensagem ajudar de verdade.
        disponiveis = ", ".join(sorted(m.stem for m in PASTA_MODELOS.glob("*.txt")))
        raise ProblemaNoDocumento(
            f"modelo ausente: não existe modelos/{tipo}.txt (disponíveis: {disponiveis})"
        )

    texto = caminho.read_text(encoding="utf-8")
    modelos_ja_lidos[tipo] = texto   # guarda na gaveta para a próxima vez
    return texto


# -----------------------------------------------------------------------------
# FUNÇÕES QUE MONTAM O DOCUMENTO
# -----------------------------------------------------------------------------
def preparar_dados(pedido, hoje):
    """Arruma os dados de UM pedido antes de colocá-los no modelo."""
    # Copia só os campos PREENCHIDOS. Campos vazios ficam de fora de
    # propósito: assim, se o modelo pedir um deles, o Template reclama
    # e nós descobrimos que está faltando.
    #   .strip() tira espaços das pontas (" " conta como vazio).
    dados = {}
    for campo, valor in pedido.items():
        if valor and valor.strip():
            dados[campo] = valor.strip()

    # Formata o valor em reais (se ele existir).
    if "valor" in dados:
        dados["valor"] = formatar_moeda(dados["valor"])

    # Confere o formato do CNPJ (se ele existir).
    # fullmatch = o texto INTEIRO precisa seguir o padrão.
    if "cnpj" in dados and not PADRAO_CNPJ.fullmatch(dados["cnpj"]):
        raise ProblemaNoDocumento(
            f"CNPJ inválido: '{dados['cnpj']}' (formato esperado 00.000.000/0000-00)"
        )

    # Campos que o próprio script cria (não vêm da planilha).
    dados["data_hoje"] = data_por_extenso(hoje)
    return dados


def preencher_modelo(texto_modelo, dados):
    """Troca cada $campo do modelo pelo valor correspondente."""
    try:
        # substitute() é "rigoroso": se o modelo tem $cnpj e o dicionário
        # não tem "cnpj", ele dá KeyError em vez de deixar o espaço em branco.
        return Template(texto_modelo).substitute(dados)
    except KeyError as erro:
        # erro.args[0] é o NOME do campo que faltou (ex.: "cnpj").
        raise ProblemaNoDocumento(f"campo faltando: '{erro.args[0]}' está vazio na planilha")
    except ValueError:
        # Acontece quando o modelo tem um $ solto (ex.: "R$ 100").
        # Para escrever um cifrão de verdade no modelo, use $$.
        raise ProblemaNoDocumento("modelo com '$' solto: para escrever um cifrão use $$")


def separar_blocos(texto):
    """Divide o texto preenchido em blocos: título, subtítulo e parágrafos.

    Regras do modelo (bem simples, de propósito):
      - linha que começa com "# "  -> título do documento
      - linha que começa com "## " -> subtítulo (ex.: uma cláusula)
      - linha em branco            -> separa um parágrafo do outro
      - linhas seguidas            -> ficam no mesmo parágrafo, uma embaixo
                                      da outra (bom para assinaturas)

    Devolve uma lista de pares, por exemplo:
      [("titulo", "RECIBO Nº 2"), ("paragrafo", "Recebemos de ...")]
    """
    blocos = []
    # .split("\n\n") corta o texto em cada linha em branco.
    for pedaco in texto.strip().split("\n\n"):
        pedaco = pedaco.strip()
        if not pedaco:
            continue                      # pula pedaços vazios
        if pedaco.startswith("## "):
            blocos.append(("subtitulo", pedaco[3:]))   # [3:] tira o "## "
        elif pedaco.startswith("# "):
            blocos.append(("titulo", pedaco[2:]))      # [2:] tira o "# "
        else:
            blocos.append(("paragrafo", pedaco))
    return blocos


def salvar_word(blocos, caminho):
    """Cria o arquivo .docx a partir dos blocos."""
    documento = Document()   # um documento do Word em branco

    # Fonte padrão de todo o texto.
    estilo = documento.styles["Normal"]
    estilo.font.name = "Calibri"
    estilo.font.size = Pt(11)

    for tipo, texto in blocos:
        if tipo == "titulo":
            # level=1 -> estilo "Título 1" do Word, centralizado.
            titulo = documento.add_heading(texto, level=1)
            titulo.alignment = WD_ALIGN_PARAGRAPH.CENTER
        elif tipo == "subtitulo":
            documento.add_heading(texto, level=2)
        else:
            paragrafo = documento.add_paragraph()
            paragrafo.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            # Cada linha vira um "pedaço" (run). Entre as linhas, uma quebra
            # de linha simples (como Shift+Enter no Word).
            linhas = texto.split("\n")
            for numero, linha in enumerate(linhas):
                pedaco = paragrafo.add_run(linha)
                if numero < len(linhas) - 1:      # não quebra depois da última
                    pedaco.add_break()

    documento.save(caminho)


def salvar_pdf(blocos, caminho):
    """Cria o arquivo .pdf a partir dos MESMOS blocos usados no Word."""
    # Estilos prontos do reportlab, ajustados ao nosso gosto.
    estilos = getSampleStyleSheet()
    estilo_titulo = ParagraphStyle(
        "Titulo", parent=estilos["Heading1"], alignment=TA_CENTER, fontSize=14, spaceAfter=14
    )
    estilo_subtitulo = ParagraphStyle(
        "Subtitulo", parent=estilos["Heading2"], fontSize=11, spaceBefore=8, spaceAfter=4
    )
    estilo_texto = ParagraphStyle(
        "Texto", parent=estilos["Normal"], fontSize=11, leading=16,
        alignment=TA_JUSTIFY, spaceAfter=10,
    )

    # A "história" (story) é a lista de peças que vão para a página,
    # de cima para baixo, como blocos de montar.
    historia = []
    for tipo, texto in blocos:
        # escape() protege os símbolos & < > ; depois, cada quebra de linha
        # vira <br/>, que é como o reportlab entende "pule uma linha".
        seguro = escape(texto).replace("\n", "<br/>")
        if tipo == "titulo":
            historia.append(Paragraph(seguro, estilo_titulo))
        elif tipo == "subtitulo":
            historia.append(Paragraph(seguro, estilo_subtitulo))
        else:
            # Linhas de assinatura ("____") ganham um espaço extra antes,
            # para sobrar lugar para a caneta.
            if texto.startswith("___"):
                historia.append(Spacer(1, 0.8 * cm))
            historia.append(Paragraph(seguro, estilo_texto))

    # SimpleDocTemplate = a "folha": tamanho A4 com margens de 2,5 cm.
    pdf = SimpleDocTemplate(
        str(caminho), pagesize=A4,
        leftMargin=2.5 * cm, rightMargin=2.5 * cm, topMargin=2.5 * cm, bottomMargin=2.5 * cm,
    )
    pdf.build(historia)   # monta o PDF com todas as peças


def gerar_um_documento(pedido, modelos_ja_lidos, hoje):
    """Faz TODO o trabalho de UM pedido e devolve os nomes dos arquivos criados.

    Se algo der errado, levanta ProblemaNoDocumento com o motivo.
    """
    tipo = (pedido.get("tipo") or "").strip().lower()
    if not tipo:
        raise ProblemaNoDocumento("campo faltando: 'tipo' está vazio na planilha")

    texto_modelo = carregar_modelo(tipo, modelos_ja_lidos)   # 1. pega o formulário
    dados = preparar_dados(pedido, hoje)                     # 2. arruma os dados
    texto = preencher_modelo(texto_modelo, dados)            # 3. preenche
    blocos = separar_blocos(texto)                           # 4. separa as partes

    # 5. Nome do arquivo: tipo + número com 3 dígitos + cliente.
    #    Ex.: contrato_001_alfa_comercio_de_alimentos_ltda
    #    int(...):03d -> escreve o número com zeros na frente (1 -> 001),
    #    para os arquivos ficarem em ordem na pasta.
    try:
        numero = f"{int(pedido['numero']):03d}"
    except (ValueError, TypeError):
        numero = "sem_numero"
    nome_base = f"{tipo}_{numero}_{nome_para_arquivo(dados.get('cliente', 'sem_cliente'))}"

    caminho_word = PASTA_WORD / f"{nome_base}.docx"
    caminho_pdf = PASTA_PDF / f"{nome_base}.pdf"

    try:
        salvar_word(blocos, caminho_word)   # 6. salva em Word
        salvar_pdf(blocos, caminho_pdf)     # 7. salva em PDF
    except PermissionError:
        # Comum no Windows: o arquivo antigo está aberto no Word ou no leitor.
        raise ProblemaNoDocumento(
            f"não foi possível salvar '{nome_base}': o arquivo está aberto em outro programa?"
        )

    return caminho_word.name, caminho_pdf.name


def salvar_resumo(linhas_resumo, agora):
    """Grava o resumo (o que foi criado e o que deu erro) num CSV."""
    caminho = PASTA_SAIDA / f"resumo_{agora:%Y-%m-%d_%H%M}.csv"
    with open(caminho, "w", encoding="utf-8-sig", newline="") as arquivo:
        colunas = ["numero", "tipo", "cliente", "situacao", "arquivo_word", "arquivo_pdf", "motivo"]
        escritor = csv.DictWriter(arquivo, fieldnames=colunas, delimiter=";")
        escritor.writeheader()
        escritor.writerows(linhas_resumo)
    return caminho


# -----------------------------------------------------------------------------
# PROGRAMA PRINCIPAL
# -----------------------------------------------------------------------------
def main():
    # Sem a pasta de modelos não há formulário nenhum: para tudo.
    if not PASTA_MODELOS.is_dir():
        sys.exit("ERRO: a pasta modelos/ não existe. Ela precisa ter os arquivos .txt dos modelos.")

    pedidos = ler_pedidos()
    if not pedidos:
        sys.exit("ERRO: a planilha está vazia (só tem o cabeçalho ou nada).")

    # Cria as pastas de saída (parents=True cria saida/ junto, se precisar).
    PASTA_WORD.mkdir(parents=True, exist_ok=True)
    PASTA_PDF.mkdir(parents=True, exist_ok=True)

    agora = datetime.now()
    modelos_ja_lidos = {}   # a "gaveta" de modelos, começa vazia
    resumo = []             # uma linha para cada pedido
    criados = 0
    com_erro = 0

    print(f"Gerando {len(pedidos)} documentos...\n")

    for pedido in pedidos:
        # Informações básicas para o resumo, mesmo se o pedido der erro.
        linha = {
            "numero": pedido.get("numero", ""),
            "tipo": pedido.get("tipo", ""),
            "cliente": pedido.get("cliente", ""),
        }
        try:
            arquivo_word, arquivo_pdf = gerar_um_documento(pedido, modelos_ja_lidos, agora)
            linha.update(situacao="criado", arquivo_word=arquivo_word, arquivo_pdf=arquivo_pdf)
            criados += 1
            print(f"  [OK]   {linha['tipo']:<11} nº {linha['numero']:<3} {arquivo_pdf}")
        except ProblemaNoDocumento as problema:
            # Erro "conhecido": anota o motivo e segue para o próximo pedido.
            linha.update(situacao="erro", motivo=str(problema))
            com_erro += 1
            print(f"  [ERRO] {linha['tipo']:<11} nº {linha['numero']:<3} {problema}")
        except Exception as erro:
            # Erro inesperado: também NÃO derruba o programa inteiro.
            linha.update(situacao="erro", motivo=f"erro inesperado: {type(erro).__name__}: {erro}")
            com_erro += 1
            print(f"  [ERRO] {linha['tipo']:<11} nº {linha['numero']:<3} erro inesperado: {erro}")
        resumo.append(linha)

    caminho_resumo = salvar_resumo(resumo, agora)

    # O "relatório para o chefe".
    print("\n" + "=" * 60)
    print("RESUMO")
    print("=" * 60)
    print(f"  Documentos criados: {criados} (cada um em Word e PDF)")
    print(f"  Pedidos com erro:   {com_erro}")
    print(f"  Word:   {PASTA_WORD.relative_to(PASTA_PROJETO)}/")
    print(f"  PDF:    {PASTA_PDF.relative_to(PASTA_PROJETO)}/")
    print(f"  Resumo: {caminho_resumo.relative_to(PASTA_PROJETO)}")
    if com_erro:
        print("\n  Corrija os pedidos com erro na planilha e rode de novo.")


if __name__ == "__main__":
    main()
