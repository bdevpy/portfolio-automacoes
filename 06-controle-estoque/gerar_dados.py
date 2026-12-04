# =============================================================================
# gerar_dados.py
# -----------------------------------------------------------------------------
# O QUE ESTE ARQUIVO FAZ?
# Monta o "ESTOQUE DE MENTIRA" do projeto:
#   1. dados/produtos.csv -> uma planilha simples com 15 produtos fictícios
#      (SKU, nome, categoria, fornecedor, quantidade, estoque mínimo, custo);
#   2. dados/estoque.db   -> o BANCO DE DADOS SQLite, criado a partir do CSV,
#      já com um histórico de movimentações (entradas e saídas) de novembro.
#
# ANALOGIA: antes de abrir uma loja de treino, a gente enche as prateleiras
# e escreve as primeiras páginas do "caderno de entradas e saídas".
# Se bagunçar tudo testando, é só rodar este arquivo de novo: o estoque
# volta exatamente ao mesmo estado (os números são sempre os mesmos).
#
# O QUE É SQLite?
# Um banco de dados que mora num ÚNICO ARQUIVO (estoque.db). Não precisa
# instalar servidor nenhum: o Python já vem com o "sqlite3".
# Pense numa pasta-arquivo com várias planilhas (tabelas) que o Python
# consegue consultar e alterar com segurança.
#
# IMPORTANTE: produtos, SKUs e fornecedores são INVENTADOS. Nenhum dado real.
#
# COMO RODAR:
#   python gerar_dados.py
# =============================================================================

# csv -> escrever a planilha produtos.csv (formato texto que abre no Excel).
import csv

# sqlite3 -> o banco de dados que mora num arquivo. Vem com o Python.
import sqlite3

# Path -> lidar com caminhos de pastas e arquivos em qualquer sistema.
from pathlib import Path


# -----------------------------------------------------------------------------
# CONFIGURAÇÕES
# -----------------------------------------------------------------------------
PASTA_PROJETO = Path(__file__).parent
PASTA_DADOS = PASTA_PROJETO / "dados"
ARQUIVO_CSV = PASTA_DADOS / "produtos.csv"
ARQUIVO_BANCO = PASTA_DADOS / "estoque.db"

# OS PRODUTOS: cada linha é uma "ficha de prateleira".
# (sku, nome, categoria, fornecedor, quantidade, estoque_minimo, custo_unitario)
#
# SKU = "Stock Keeping Unit", o CÓDIGO único de cada produto, como o RG dele.
# Estoque mínimo = a quantidade abaixo da qual é hora de comprar mais
# (como a luz da reserva no painel do carro).
#
# Repare: alguns produtos já começam ABAIXO do mínimo de propósito, para o
# alerta ter o que mostrar. E um deles está ZERADO.
PRODUTOS = [
    ("CX-001", "Caixa de papelão P",        "Embalagens",   "Embalagens Horizonte", 320, 200, 1.80),
    ("CX-002", "Caixa de papelão M",        "Embalagens",   "Embalagens Horizonte", 140, 150, 2.60),
    ("CX-003", "Caixa de papelão G",        "Embalagens",   "Embalagens Horizonte",  95,  80, 3.90),
    ("FT-010", "Fita adesiva 48mm",         "Embalagens",   "Adesivos Cometa",       60, 100, 4.50),
    ("PL-020", "Plástico bolha (rolo 50m)", "Embalagens",   "Embalagens Horizonte",  12,  10, 38.00),
    ("ET-030", "Etiqueta térmica 100x150",  "Expedição",    "Etiquetas Polar",        0,  20, 29.90),
    ("PA-040", "Palete de madeira PBR",     "Armazenagem",  "Madeireira Serra Azul", 45,  30, 55.00),
    ("FS-050", "Filme stretch 500mm",       "Embalagens",   "Adesivos Cometa",        8,  15, 42.00),
    ("LV-060", "Luva de proteção (par)",    "EPI",          "Segura Mais EPI",       75,  50, 7.20),
    ("CP-061", "Capacete de segurança",     "EPI",          "Segura Mais EPI",       18,  10, 32.00),
    ("CL-062", "Colete refletivo",          "EPI",          "Segura Mais EPI",        6,  12, 19.50),
    ("LT-070", "Leitor de código de barras","Equipamentos", "TecnoScan Distribuidora", 5,   3, 389.00),
    ("BT-071", "Bateria para leitor",       "Equipamentos", "TecnoScan Distribuidora", 2,   4, 89.90),
    ("CR-080", "Carrinho plataforma",       "Equipamentos", "Rodas Fortes Ltda",      7,   4, 420.00),
    ("SC-090", "Saco plástico 40x60",       "Embalagens",   "Embalagens Horizonte", 900, 500, 0.35),
]

# AS MOVIMENTAÇÕES DE NOVEMBRO (o "caderno" que já começa com algumas páginas).
# (data_hora, sku, tipo, quantidade, observação)
# São só HISTÓRICO: as quantidades da lista acima já são o resultado final.
MOVIMENTACOES = [
    ("2026-11-03 08:15", "CX-001", "entrada", 300, "NF 5501 Embalagens Horizonte"),
    ("2026-11-05 14:40", "CX-002", "saida",    80, "Pedido 1187"),
    ("2026-11-10 09:05", "FT-010", "saida",    40, "Pedido 1201"),
    ("2026-11-12 16:30", "ET-030", "saida",    25, "Expedição semanal"),
    ("2026-11-18 10:20", "PA-040", "entrada",  20, "NF 7720 Madeireira Serra Azul"),
    ("2026-11-21 11:00", "FS-050", "saida",    10, "Pedido 1240"),
    ("2026-11-25 15:45", "CL-062", "saida",     6, "Equipe nova do turno B"),
    ("2026-11-28 17:10", "BT-071", "saida",     2, "Troca de baterias"),
]


def gerar_csv():
    """Escreve a planilha dados/produtos.csv."""
    PASTA_DADOS.mkdir(exist_ok=True)  # cria a pasta dados/ se ela não existir

    # newline="" evita linhas em branco extras no Windows.
    # utf-8-sig coloca uma "marca" no início que faz o Excel entender os acentos.
    with open(ARQUIVO_CSV, "w", encoding="utf-8-sig", newline="") as arquivo:
        escritor = csv.writer(arquivo)
        escritor.writerow(["sku", "nome", "categoria", "fornecedor",
                           "quantidade", "estoque_minimo", "custo_unitario"])
        escritor.writerows(PRODUTOS)  # escreve todas as linhas de uma vez


def gerar_banco():
    """Cria o banco dados/estoque.db com as tabelas e os dados iniciais."""

    # Se o banco já existe, apagamos para começar do zero (só este arquivo).
    if ARQUIVO_BANCO.exists():
        ARQUIVO_BANCO.unlink()

    # connect() abre o banco (e cria o arquivo, se ele não existir).
    # "with" garante que tudo é SALVO (commit) no final, se não der erro.
    conexao = sqlite3.connect(ARQUIVO_BANCO)
    with conexao:
        # CREATE TABLE = criar uma "planilha" dentro do banco, dizendo o
        # nome e o TIPO de cada coluna. As regras (CHECK) são o "segurança
        # da porta": o banco recusa quantidade negativa, mesmo que o código
        # tenha um erro.
        conexao.execute("""
            CREATE TABLE produtos (
                sku            TEXT PRIMARY KEY,           -- código único (o "RG")
                nome           TEXT NOT NULL,
                categoria      TEXT NOT NULL,
                fornecedor     TEXT NOT NULL,
                quantidade     INTEGER NOT NULL CHECK (quantidade >= 0),
                estoque_minimo INTEGER NOT NULL CHECK (estoque_minimo >= 0),
                custo_unitario REAL NOT NULL CHECK (custo_unitario >= 0)
            )
        """)

        # A tabela de movimentações é o "caderno": cada linha é uma entrada
        # ou saída. "REFERENCES produtos(sku)" quer dizer que só podemos
        # anotar movimentações de produtos que EXISTEM.
        conexao.execute("""
            CREATE TABLE movimentacoes (
                id         INTEGER PRIMARY KEY AUTOINCREMENT,  -- número da linha
                data_hora  TEXT NOT NULL,
                sku        TEXT NOT NULL REFERENCES produtos(sku),
                tipo       TEXT NOT NULL CHECK (tipo IN ('entrada', 'saida')),
                quantidade INTEGER NOT NULL CHECK (quantidade > 0),
                observacao TEXT
            )
        """)

        # executemany = repetir o mesmo INSERT para cada item da lista.
        # Os "?" são espaços em branco que o sqlite3 preenche com segurança
        # (NUNCA monte o comando juntando textos: isso abre brecha para
        # ataques chamados "SQL injection").
        conexao.executemany(
            "INSERT INTO produtos VALUES (?, ?, ?, ?, ?, ?, ?)", PRODUTOS
        )
        conexao.executemany(
            "INSERT INTO movimentacoes (data_hora, sku, tipo, quantidade, observacao)"
            " VALUES (?, ?, ?, ?, ?)",
            MOVIMENTACOES,
        )
    conexao.close()  # fecha o arquivo do banco


if __name__ == "__main__":
    gerar_csv()
    gerar_banco()
    abaixo = sum(1 for p in PRODUTOS if p[4] < p[5])
    print(f"Planilha criada: {ARQUIVO_CSV.relative_to(PASTA_PROJETO)}")
    print(f"Banco criado:    {ARQUIVO_BANCO.relative_to(PASTA_PROJETO)}")
    print(f"{len(PRODUTOS)} produtos ({abaixo} abaixo do mínimo) e "
          f"{len(MOVIMENTACOES)} movimentações de exemplo.")
