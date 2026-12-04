# =============================================================================
# gerar_dados.py
# -----------------------------------------------------------------------------
# O QUE ESTE ARQUIVO FAZ?
# Cria os DADOS FICTÍCIOS do projeto:
#   1. dados/clientes.csv  -> lista de clientes com fatura em aberto
#   2. anexos/fatura_XXX.pdf -> uma fatura em PDF para cada cliente
#
# ANALOGIA: antes de treinar um carteiro, montamos uma "cidade de brinquedo"
# com casas e cartas de mentira. Assim ele pode praticar sem incomodar ninguém.
#
# IMPORTANTE: todos os e-mails usam o domínio "example.com", que é RESERVADO
# para testes (ninguém no mundo recebe e-mail nele). Ou seja: mesmo que algo
# dê errado, nenhuma pessoa real vai receber essas mensagens.
# =============================================================================

# csv -> ler e escrever arquivos CSV (planilhas em texto, separadas por vírgula).
import csv

# random -> sortear números (valores, datas). Útil para inventar dados.
import random

# date e timedelta -> trabalhar com datas ("hoje + 10 dias").
from datetime import date, timedelta

# Path -> lidar com caminhos de pastas e arquivos em qualquer sistema.
from pathlib import Path

# FPDF -> biblioteca que "desenha" arquivos PDF.
# Só este arquivo usa ela. O script principal usa apenas o Python puro.
from fpdf import FPDF


# -----------------------------------------------------------------------------
# CONFIGURAÇÕES
# -----------------------------------------------------------------------------
PASTA_PROJETO = Path(__file__).parent          # a pasta onde este arquivo está
PASTA_DADOS = PASTA_PROJETO / "dados"
PASTA_ANEXOS = PASTA_PROJETO / "anexos"

# "Semente" do sorteio: com o mesmo número, o sorteio sai SEMPRE igual.
# Assim, quem rodar o projeto vai ver os mesmos dados que aparecem no README.
random.seed(42)

# Data de referência fixa (para os dados não mudarem a cada dia).
HOJE = date(2026, 12, 4)

# Clientes inventados: (nome do contato, empresa).
CLIENTES = [
    ("Ana Ribeiro", "Padaria Pão Dourado"),
    ("Bruno Carvalho", "Oficina Carvalho Motors"),
    ("Carla Mendes", "Clínica Sorriso Feliz"),
    ("Diego Fernandes", "Mercadinho Bom Preço"),
    ("Elisa Moura", "Studio Elisa Fitness"),
    ("Fábio Nogueira", "Transportes Rota Certa"),
    ("Gabriela Lopes", "Pet Shop Amigo Fiel"),
    ("Henrique Duarte", "Construtora Base Forte"),
    ("Isabela Rocha", "Floricultura Jardim Vivo"),
    ("João Pacheco", "Gráfica Impressão Rápida"),
]


def criar_email(nome):
    """Transforma 'Ana Ribeiro' em 'ana.ribeiro@example.com'."""
    # Tabela de troca: letras com acento -> letras sem acento.
    sem_acento = str.maketrans("áàâãéêíóôõúçÁÉÍÓÚÇ", "aaaaeeiooouc" + "AEIOUC")
    usuario = nome.translate(sem_acento).lower().replace(" ", ".")
    return f"{usuario}@example.com"


def criar_fatura_pdf(caminho, cliente):
    """Desenha uma fatura simples em PDF para um cliente."""
    pdf = FPDF()          # uma "folha em branco"
    pdf.add_page()        # adiciona a página 1

    # Título
    pdf.set_font("Helvetica", "B", 20)            # fonte, negrito, tamanho 20
    pdf.cell(0, 12, "FATURA", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 11)
    pdf.cell(0, 8, "Empresa Fictícia de Serviços Ltda.", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(6)             # pula uma linha em branco

    # Dados da fatura, um por linha.
    linhas = [
        ("Número", cliente["numero_fatura"]),
        ("Cliente", cliente["empresa"]),
        ("Contato", cliente["nome"]),
        ("Descrição", cliente["descricao"]),
        ("Valor", f"R$ {cliente['valor']}"),
        ("Vencimento", cliente["vencimento"]),
    ]
    for rotulo, valor in linhas:
        pdf.set_font("Helvetica", "B", 12)
        pdf.cell(40, 9, f"{rotulo}:")
        pdf.set_font("Helvetica", "", 12)
        pdf.cell(0, 9, str(valor), new_x="LMARGIN", new_y="NEXT")

    pdf.ln(8)
    pdf.set_font("Helvetica", "I", 9)
    pdf.cell(0, 6, "Documento fictício gerado para fins de demonstração.")
    pdf.output(str(caminho))  # salva o desenho no arquivo


def main():
    # Cria as pastas se ainda não existirem (exist_ok=True: "se já existir, tudo bem").
    PASTA_DADOS.mkdir(exist_ok=True)
    PASTA_ANEXOS.mkdir(exist_ok=True)

    servicos = ["Manutenção mensal", "Consultoria", "Licença de software", "Suporte técnico"]
    clientes = []

    # enumerate(lista, start=1) entrega o número da volta junto: 1, 2, 3...
    for numero, (nome, empresa) in enumerate(CLIENTES, start=1):
        valor = round(random.uniform(250, 4800), 2)           # valor entre 250 e 4800
        dias = random.randint(-5, 15)                          # vence entre 5 dias atrás e 15 à frente
        vencimento = HOJE + timedelta(days=dias)
        numero_fatura = f"FAT-2026-{numero:03d}"              # 1 -> "001"

        clientes.append({
            "nome": nome,
            "empresa": empresa,
            "email": criar_email(nome),
            "numero_fatura": numero_fatura,
            "descricao": random.choice(servicos),
            # Valor no formato brasileiro: 1.234,56
            "valor": f"{valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", "."),
            "vencimento": vencimento.strftime("%d/%m/%Y"),    # data no formato 04/12/2026
            "anexo": f"fatura_{numero:03d}.pdf",
        })

    # Dois "casos-problema" de propósito, para mostrar que o script sabe lidar com erros:
    # 1) um e-mail digitado errado (sem @)
    clientes[3]["email"] = "diego.fernandes.example.com"
    # 2) um anexo que não existe (o PDF não será criado)
    clientes[7]["anexo"] = "fatura_inexistente.pdf"

    # Cria um PDF para cada cliente (menos o caso do anexo inexistente).
    for cliente in clientes:
        caminho_pdf = PASTA_ANEXOS / cliente["anexo"]
        if cliente["anexo"] != "fatura_inexistente.pdf":
            criar_fatura_pdf(caminho_pdf, cliente)

    # Escreve o CSV. newline="" evita linhas em branco extras no Windows.
    # encoding="utf-8" garante que acentos (ç, ã, é) sejam salvos corretamente.
    caminho_csv = PASTA_DADOS / "clientes.csv"
    with open(caminho_csv, "w", newline="", encoding="utf-8") as arquivo:
        escritor = csv.DictWriter(arquivo, fieldnames=list(clientes[0].keys()))
        escritor.writeheader()        # primeira linha: nomes das colunas
        escritor.writerows(clientes)  # as demais linhas: um cliente por linha

    print(f"✅ {len(clientes)} clientes salvos em: {caminho_csv}")
    print(f"✅ Faturas em PDF salvas em: {PASTA_ANEXOS}")


# Só roda o main() se o arquivo for executado diretamente (python gerar_dados.py).
if __name__ == "__main__":
    main()
