# =============================================================================
# extrair_pdfs.py
# -----------------------------------------------------------------------------
# O QUE ESTE ARQUIVO FAZ?
# Lê TODAS as notas fiscais em PDF da pasta pdfs/, encontra em cada uma os
# dados importantes (número, data, fornecedor, CNPJ, descrição e valor) e
# junta tudo numa PLANILHA DO EXCEL. Notas com problema não travam o programa:
# elas vão para uma aba separada, com o motivo explicado.
#
# ANALOGIA: pense num estagiário com um marca-texto.
#   - Ele pega a pilha de notas (pasta pdfs/).
#   - Em cada nota, procura as palavras-chave ("Número da nota:", "CNPJ:"...)
#     e copia o que vem logo depois delas.
#   - Passa tudo a limpo numa planilha.
#   - Se uma nota está rasgada ou ilegível, ele não para o trabalho: separa
#     a nota num "cantinho de problemas" e anota o motivo.
#   - No fim, avisa o chefe: "7 notas digitadas, 3 com problema".
#
# COMO RODAR:
#   python gerar_dados.py     (cria os PDFs fictícios, só na primeira vez)
#   python extrair_pdfs.py    (lê os PDFs e gera a planilha)
# =============================================================================

# --- Ferramentas da biblioteca padrão (já vêm com o Python) ---

# re -> "expressões regulares": um jeito de descrever um PADRÃO de texto,
# como "um número com 4 dígitos" ou "o que vem depois de 'CNPJ:'".
# É o nosso "Ctrl+F turbinado".
import re

# sys -> encerrar o programa com uma mensagem quando algo essencial falta.
import sys

# datetime -> pegar a data e hora atuais (para o nome da planilha).
from datetime import datetime

# Path -> lidar com caminhos de pastas e arquivos em qualquer sistema.
from pathlib import Path

# --- Bibliotecas externas (instaladas pelo requirements.txt) ---

# pdfplumber -> abre um PDF e "puxa" o texto de dentro dele.
import pdfplumber

# pandas -> monta a tabela e salva em Excel (usa o openpyxl por baixo).
import pandas as pd


# -----------------------------------------------------------------------------
# CONFIGURAÇÕES
# -----------------------------------------------------------------------------
PASTA_PROJETO = Path(__file__).parent
PASTA_PDFS = PASTA_PROJETO / "pdfs"        # onde estão as notas
PASTA_SAIDA = PASTA_PROJETO / "saida"      # onde a planilha será salva

# O "MAPA DO TESOURO": para cada campo, o padrão que mostra onde ele está.
#
# Como ler um padrão (expressão regular), peça por peça:
#   "Número da nota:"  -> procure exatamente este texto
#   \s*                -> seguido de espaços (zero ou mais)
#   (\d+)              -> e GUARDE (os parênteses guardam) um ou mais dígitos
#
# Outras peças que aparecem abaixo:
#   \d{2}  -> exatamente 2 dígitos        .   -> um ponto de verdade (com \)
#   (.+)   -> guarde "qualquer coisa" até o fim da linha
#   [\d.,]+ -> guarde dígitos, pontos e vírgulas (ex.: 4.370,78)
#
# Atenção: re.search devolve a PRIMEIRA ocorrência. Na nota, o prestador
# aparece ANTES do tomador, então "Razão social:" e "CNPJ:" pegam o prestador.
# É justamente quem queremos: o fornecedor que emitiu a nota.
CAMPOS = {
    "numero_nota":    r"Número da nota:\s*(\d+)",
    "data_emissao":   r"Data de emissão:\s*(\d{2}/\d{2}/\d{4})",
    "fornecedor":     r"Razão social:\s*(.+)",
    "cnpj_fornecedor": r"CNPJ:\s*(\d{2}\.\d{3}\.\d{3}/\d{4}-\d{2})",
    "descricao":      r"Descrição:\s*(.+)",
    "valor_total":    r"Valor total:\s*R\$\s*([\d.,]+)",
}


# -----------------------------------------------------------------------------
# ERRO PERSONALIZADO
# -----------------------------------------------------------------------------
class ProblemaNaNota(Exception):
    """Um erro "com nome próprio" para problemas que NÓS detectamos.

    Analogia: em vez de só dizer "deu ruim", o estagiário preenche um
    formulário de ocorrência com o motivo exato ("falta o valor total").
    """


# -----------------------------------------------------------------------------
# FUNÇÕES (cada uma faz UMA tarefa pequena)
# -----------------------------------------------------------------------------
def ler_texto_do_pdf(caminho):
    """Abre o PDF e devolve todo o texto dele, página por página, juntado."""
    try:
        # "with" abre o arquivo e FECHA sozinho no final, mesmo se der erro.
        # É como uma porta com mola: você entra, faz o que precisa, ela fecha.
        with pdfplumber.open(caminho) as pdf:
            # Para cada página, extrai o texto. "or ''" troca "nada" (None)
            # por texto vazio, para o join não quebrar.
            paginas = [pagina.extract_text() or "" for pagina in pdf.pages]
    except Exception as erro:
        # Qualquer falha ao ABRIR o arquivo = PDF estragado ou que não é PDF.
        raise ProblemaNaNota(
            f"PDF ilegível ou corrompido (não foi possível abrir: {type(erro).__name__})"
        )

    # "\n".join junta as páginas, colocando uma quebra de linha entre elas.
    texto = "\n".join(paginas)

    # .strip() tira espaços das pontas. Se não sobrou nada, o PDF não tem texto.
    if not texto.strip():
        raise ProblemaNaNota(
            "PDF sem texto: provavelmente é uma imagem escaneada (precisaria de OCR)"
        )
    return texto


def converter_valor(texto_valor):
    """Transforma '4.370,78' (texto em reais) em 4370.78 (número de verdade).

    Por que isso? O Excel só consegue SOMAR números, não textos.
    O Python usa ponto para decimais e não usa separador de milhar, então:
      1º tiramos os pontos de milhar:  '4.370,78' -> '4370,78'
      2º trocamos a vírgula por ponto: '4370,78'  -> '4370.78'
    """
    return float(texto_valor.replace(".", "").replace(",", "."))


def formatar_reais(valor):
    """Faz o caminho de volta, só para MOSTRAR na tela: 4370.78 -> '4.370,78'."""
    # O Python escreve "4,370.78" (americano). Trocamos: , -> X, . -> , e X -> .
    return f"{valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def extrair_campos(texto):
    """Procura cada campo do "mapa" no texto. Devolve um dicionário com os dados."""
    dados = {}
    faltando = []

    # .items() entrega o par (nome do campo, padrão) a cada volta.
    for campo, padrao in CAMPOS.items():
        encontrado = re.search(padrao, texto)
        if encontrado:
            # .group(1) = o que ficou guardado nos parênteses do padrão.
            dados[campo] = encontrado.group(1).strip()
        else:
            faltando.append(campo)

    # Se faltou algum campo, a nota não está completa: avisamos quais.
    if faltando:
        nomes = [campo.replace("_", " ") for campo in faltando]   # valor_total -> valor total
        raise ProblemaNaNota(f"Campo não encontrado: {', '.join(nomes)}")

    # O valor vira número, para poder somar no Excel.
    dados["valor_total"] = converter_valor(dados["valor_total"])
    return dados


def salvar_planilha(notas, problemas):
    """Salva um Excel com duas abas: 'Notas' (sucesso) e 'Problemas'."""
    PASTA_SAIDA.mkdir(exist_ok=True)
    carimbo = datetime.now().strftime("%Y-%m-%d_%H%M")      # ex.: 2026-12-04_1130
    caminho = PASTA_SAIDA / f"notas_extraidas_{carimbo}.xlsx"

    # DataFrame = a "tabela" do pandas. Uma lista de dicionários vira linhas.
    tabela_notas = pd.DataFrame(notas)
    tabela_problemas = pd.DataFrame(problemas, columns=["arquivo", "motivo"])

    # Nomes de colunas mais bonitos para quem vai abrir a planilha.
    tabela_notas = tabela_notas.rename(columns={
        "arquivo": "Arquivo",
        "numero_nota": "Nº da nota",
        "data_emissao": "Data de emissão",
        "fornecedor": "Fornecedor",
        "cnpj_fornecedor": "CNPJ do fornecedor",
        "descricao": "Descrição",
        "valor_total": "Valor total (R$)",
    })
    tabela_problemas.columns = ["Arquivo", "Motivo"]

    # ExcelWriter = um "caderno" onde escrevemos várias abas no mesmo arquivo.
    with pd.ExcelWriter(caminho, engine="openpyxl") as caderno:
        tabela_notas.to_excel(caderno, sheet_name="Notas", index=False)
        tabela_problemas.to_excel(caderno, sheet_name="Problemas", index=False)

        # Acabamento: largura das colunas e formato de moeda.
        for nome_aba, aba in caderno.sheets.items():
            for coluna in aba.columns:
                # Mede o maior texto da coluna para ajustar a largura.
                maior = max(len(str(celula.value or "")) for celula in coluna)
                aba.column_dimensions[coluna[0].column_letter].width = min(maior + 2, 70)
            aba.freeze_panes = "A2"   # congela o cabeçalho ao rolar a planilha

        aba_notas = caderno.sheets["Notas"]
        if notas:
            ultima_linha = len(notas) + 1
            # Coluna G = valor. Formato de moeda brasileira com 2 casas.
            for linha in range(2, ultima_linha + 1):
                aba_notas[f"G{linha}"].number_format = '"R$" #,##0.00'
            # Linha de TOTAL com uma fórmula do Excel (soma de verdade).
            aba_notas[f"F{ultima_linha + 1}"] = "TOTAL"
            aba_notas[f"G{ultima_linha + 1}"] = f"=SUM(G2:G{ultima_linha})"
            aba_notas[f"G{ultima_linha + 1}"].number_format = '"R$" #,##0.00'

    return caminho


def main():
    # 1) Confere se a pasta de PDFs existe e tem arquivos.
    if not PASTA_PDFS.exists():
        sys.exit(f"❌ Pasta não encontrada: {PASTA_PDFS}\n"
                 "   Rode primeiro: python gerar_dados.py")

    # sorted() deixa em ordem alfabética: nota_01, nota_02...
    arquivos = sorted(PASTA_PDFS.glob("*.pdf"))
    if not arquivos:
        sys.exit(f"❌ Nenhum PDF encontrado em: {PASTA_PDFS}\n"
                 "   Rode primeiro: python gerar_dados.py")

    print(f"📂 {len(arquivos)} PDFs encontrados. Lendo...\n")

    notas = []       # notas lidas com sucesso
    problemas = []   # notas com problema (arquivo + motivo)

    # 2) Lê um PDF por vez. Se um der problema, anotamos e SEGUIMOS para o próximo.
    for arquivo in arquivos:
        try:
            texto = ler_texto_do_pdf(arquivo)
            dados = extrair_campos(texto)
        except ProblemaNaNota as problema:
            # Problema que nós mesmos detectamos: anota e continua.
            problemas.append({"arquivo": arquivo.name, "motivo": str(problema)})
            print(f"  ⚠️  {arquivo.name}: {problema}")
            continue   # pula para o próximo arquivo do for
        except Exception as erro:
            # Rede de segurança para qualquer erro inesperado.
            problemas.append({"arquivo": arquivo.name,
                              "motivo": f"Erro inesperado: {erro}"})
            print(f"  ❌ {arquivo.name}: erro inesperado ({erro})")
            continue

        # Se chegou aqui, deu tudo certo com este arquivo.
        # {"arquivo": ..., **dados} = um dicionário novo com o nome + os dados.
        notas.append({"arquivo": arquivo.name, **dados})
        print(f"  ✅ {arquivo.name}: nota {dados['numero_nota']} "
              f"- {dados['fornecedor']} - R$ {formatar_reais(dados['valor_total'])}")

    # 3) Salva a planilha (mesmo que só existam problemas, para registrar).
    caminho = salvar_planilha(notas, problemas)

    # 4) Resumo final, como o recado do estagiário para o chefe.
    total_valor = sum(nota["valor_total"] for nota in notas)
    print("\n===== RESUMO =====")
    print(f"PDFs encontrados:         {len(arquivos)}")
    print(f"✅ Extraídos com sucesso: {len(notas)}")
    print(f"⚠️  Com problema (pulados): {len(problemas)}")
    print(f"💰 Valor total extraído:  R$ {formatar_reais(total_valor)}")
    print(f"📊 Planilha salva em: {caminho}")
    if problemas:
        print("   Veja a aba 'Problemas' para saber o que conferir à mão.")


# Só roda o main() se o arquivo for executado diretamente (python extrair_pdfs.py).
if __name__ == "__main__":
    main()
