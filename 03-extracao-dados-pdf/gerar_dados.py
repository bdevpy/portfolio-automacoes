# =============================================================================
# gerar_dados.py
# -----------------------------------------------------------------------------
# O QUE ESTE ARQUIVO FAZ?
# Cria NOTAS FISCAIS DE SERVIÇO FICTÍCIAS em PDF, dentro da pasta pdfs/.
# São esses PDFs que o script principal (extrair_pdfs.py) vai ler.
#
# ANALOGIA: antes de treinar um estagiário a digitar notas fiscais numa
# planilha, montamos uma "pilha de notas de mentira" para ele praticar.
#
# Para o treino ficar realista, a pilha tem 3 notas COM PROBLEMA de propósito:
#   1. uma nota SEM o campo "Valor total"      -> campo não encontrado
#   2. um PDF "escaneado" (só imagem, sem texto) -> não dá para ler o texto
#   3. um arquivo .pdf CORROMPIDO (estragado)    -> não abre
#
# IMPORTANTE: todos os nomes, CNPJs e valores são INVENTADOS.
# Os CNPJs são sorteados e não pertencem a nenhuma empresa real.
# =============================================================================

# random -> sortear números (valores, datas, CNPJs).
import random

# date e timedelta -> trabalhar com datas ("dia 1º + 10 dias").
from datetime import date, timedelta

# Path -> lidar com caminhos de pastas e arquivos em qualquer sistema.
from pathlib import Path

# FPDF -> biblioteca que "desenha" arquivos PDF (só este arquivo usa ela).
from fpdf import FPDF


# -----------------------------------------------------------------------------
# CONFIGURAÇÕES
# -----------------------------------------------------------------------------
PASTA_PROJETO = Path(__file__).parent
PASTA_PDFS = PASTA_PROJETO / "pdfs"

# "Semente" do sorteio: com o mesmo número, o sorteio sai SEMPRE igual.
# Assim, quem rodar o projeto vê os mesmos dados que aparecem no README.
random.seed(2026)

# A nossa empresa (quem RECEBE as notas, o "tomador" do serviço).
NOSSA_EMPRESA = "Logística Exemplo Ltda."

# Fornecedores inventados (quem PRESTA o serviço e emite a nota) e o serviço.
FORNECEDORES = [
    ("Limpeza Brilho Total Ltda.", "Limpeza do galpão - novembro/2026"),
    ("TechNet Suporte em TI ME", "Suporte técnico e manutenção de computadores"),
    ("Vigilância Olho Vivo S.A.", "Segurança patrimonial - 30 dias"),
    ("Contábil Números Certos Ltda.", "Honorários contábeis - novembro/2026"),
    ("Frota Leve Manutenção ME", "Revisão de 3 empilhadeiras"),
    ("Jardins Verdes Paisagismo", "Manutenção de áreas verdes"),
    ("Treina Mais Cursos Ltda.", "Treinamento de NR-11 para 12 operadores"),
    ("Dedetiza Já Controle de Pragas", "Dedetização trimestral do armazém"),
    ("Etiquetas & Cia Gráfica", "Impressão de 5.000 etiquetas"),
    ("Climatiza Ar-Condicionado ME", "Manutenção preventiva de ar-condicionado"),
]


def gerar_cnpj():
    """Sorteia um CNPJ no formato 00.000.000/0001-00 (número inventado)."""
    # Um CNPJ tem 14 dígitos. Sorteamos 8, depois "0001" (matriz) e mais 2.
    raiz = "".join(str(random.randint(0, 9)) for _ in range(8))
    final = "".join(str(random.randint(0, 9)) for _ in range(2))
    return f"{raiz[:2]}.{raiz[2:5]}.{raiz[5:8]}/0001-{final}"


def formatar_reais(valor):
    """Transforma 1234.5 em '1.234,50' (formato brasileiro)."""
    # O Python escreve "1,234.50" (formato americano). Trocamos os sinais:
    # vírgula vira X, ponto vira vírgula, X vira ponto.
    return f"{valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def criar_nota_pdf(caminho, nota, incluir_valor=True):
    """Desenha uma nota fiscal de serviço simples em PDF."""
    pdf = FPDF()       # uma "folha em branco"
    pdf.add_page()     # adiciona a página 1

    # Cabeçalho
    pdf.set_font("Helvetica", "B", 16)
    pdf.cell(0, 10, "NOTA FISCAL DE SERVIÇO ELETRÔNICA (FICTÍCIA)",
             new_x="LMARGIN", new_y="NEXT", align="C")
    pdf.set_font("Helvetica", "", 11)
    pdf.cell(0, 8, f"Número da nota: {nota['numero']}", new_x="LMARGIN", new_y="NEXT")
    pdf.cell(0, 8, f"Data de emissão: {nota['emissao']}", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(4)

    # Blocos de informação: um título em negrito e as linhas abaixo dele.
    blocos = [
        ("PRESTADOR DO SERVIÇO", [
            f"Razão social: {nota['prestador']}",
            f"CNPJ: {nota['cnpj_prestador']}",
        ]),
        ("TOMADOR DO SERVIÇO", [
            f"Razão social: {NOSSA_EMPRESA}",
            f"CNPJ: {nota['cnpj_tomador']}",
        ]),
        ("DISCRIMINAÇÃO DO SERVIÇO", [
            f"Descrição: {nota['descricao']}",
        ]),
    ]
    for titulo, linhas in blocos:
        pdf.set_font("Helvetica", "B", 12)
        pdf.cell(0, 9, titulo, new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("Helvetica", "", 11)
        for linha in linhas:
            pdf.cell(0, 7, linha, new_x="LMARGIN", new_y="NEXT")
        pdf.ln(3)

    # O valor só é escrito se incluir_valor for True (para criar a nota "com defeito").
    if incluir_valor:
        pdf.set_font("Helvetica", "B", 13)
        pdf.cell(0, 10, f"Valor total: R$ {nota['valor']}", new_x="LMARGIN", new_y="NEXT")

    pdf.ln(8)
    pdf.set_font("Helvetica", "I", 9)
    pdf.cell(0, 6, "Documento fictício gerado para fins de demonstração. Sem valor fiscal.")
    pdf.output(str(caminho))  # salva o desenho no arquivo


def criar_pdf_escaneado(caminho):
    """Cria um PDF SEM TEXTO, só com desenhos (simula uma nota escaneada).

    Quando alguém escaneia um papel, o PDF vira uma FOTO: nossos olhos leem,
    mas para o computador são só pontinhos coloridos, não letras.
    """
    pdf = FPDF()
    pdf.add_page()
    pdf.set_fill_color(200, 200, 200)  # cinza claro
    # Desenha "faixas" cinzas que parecem linhas de texto numa foto borrada.
    for i in range(12):
        pdf.rect(x=20, y=30 + i * 12, w=random.randint(80, 170), h=5, style="F")
    pdf.output(str(caminho))


def criar_pdf_corrompido(caminho):
    """Cria um arquivo com nome .pdf, mas com conteúdo estragado.

    É como uma caixa com a etiqueta "PDF", mas dentro só tem papel picado.
    Acontece com downloads interrompidos ou anexos danificados.
    """
    caminho.write_bytes(b"%PDF-1.4\nEste arquivo foi corrompido no download...")


def main():
    # Cria a pasta pdfs/ se não existir (exist_ok=True: "se já existir, tudo bem").
    PASTA_PDFS.mkdir(exist_ok=True)

    # Apaga PDFs antigos para começar sempre do zero.
    for antigo in PASTA_PDFS.glob("*.pdf"):
        antigo.unlink()

    cnpj_nossa_empresa = gerar_cnpj()
    primeiro_dia = date(2026, 11, 1)

    # enumerate(lista, start=1) entrega o número da volta junto: 1, 2, 3...
    for numero, (prestador, descricao) in enumerate(FORNECEDORES, start=1):
        nota = {
            "numero": f"{random.randint(1000, 9999)}",
            "emissao": (primeiro_dia + timedelta(days=random.randint(0, 29))).strftime("%d/%m/%Y"),
            "prestador": prestador,
            "cnpj_prestador": gerar_cnpj(),
            "cnpj_tomador": cnpj_nossa_empresa,
            "descricao": descricao,
            "valor": formatar_reais(round(random.uniform(180, 9500), 2)),
        }
        caminho = PASTA_PDFS / f"nota_{numero:02d}.pdf"   # 1 -> "nota_01.pdf"

        # Os 3 casos-problema de propósito:
        if numero == 4:
            criar_nota_pdf(caminho, nota, incluir_valor=False)  # sem o valor
        elif numero == 7:
            criar_pdf_escaneado(caminho)                        # só imagem
        elif numero == 9:
            criar_pdf_corrompido(caminho)                       # arquivo estragado
        else:
            criar_nota_pdf(caminho, nota)                       # nota normal

    total = len(list(PASTA_PDFS.glob("*.pdf")))
    print(f"✅ {total} PDFs fictícios criados em: {PASTA_PDFS}")
    print("   (3 deles têm problemas de propósito: sem valor, escaneado e corrompido)")


# Só roda o main() se o arquivo for executado diretamente (python gerar_dados.py).
if __name__ == "__main__":
    main()
