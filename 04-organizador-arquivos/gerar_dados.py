# =============================================================================
# gerar_dados.py
# -----------------------------------------------------------------------------
# O QUE ESTE ARQUIVO FAZ?
# Cria uma "PASTA BAGUNÇADA" de mentira, chamada bagunca/, cheia de arquivos
# com nomes desorganizados (maiúsculas, acentos, espaços, extensões em
# MAIÚSCULA...). É nela que o script principal (organizar_arquivos.py) vai
# trabalhar.
#
# ANALOGIA: antes de ensinar alguém a arrumar um armário, a gente monta um
# "armário de treino" todo bagunçado. Se der errado, é só montar de novo.
#
# Os arquivos são FALSOS: um ".pdf" daqui é só um arquivinho de texto com
# a extensão .pdf. Para o organizador, o que importa é o NOME, a EXTENSÃO e
# a DATA do arquivo, não o conteúdo.
#
# IMPORTANTE: todos os nomes de clientes (Alfa, Beta, Gama, Delta) são
# INVENTADOS. Nenhum dado real.
#
# COMO RODAR:
#   python gerar_dados.py
# Pode rodar quantas vezes quiser: ele apaga SÓ a pasta bagunca/ antiga
# (que ele mesmo criou) e monta uma nova, sempre igual.
# =============================================================================

# os -> conversa com o sistema operacional. Aqui usamos os.utime, que
# "carimba" uma data de modificação num arquivo (como se ele tivesse sido
# salvo naquele dia).
import os

# shutil -> operações com pastas inteiras. Usamos shutil.rmtree para apagar
# a bagunca/ ANTIGA antes de montar a nova (só ela, mais nada).
import shutil

# datetime -> representar datas e horas ("12/10/2026 às 09:30").
from datetime import datetime

# Path -> lidar com caminhos de pastas e arquivos em qualquer sistema
# (Windows usa "\", Linux/Mac usa "/"; o Path cuida disso por nós).
from pathlib import Path


# -----------------------------------------------------------------------------
# CONFIGURAÇÕES
# -----------------------------------------------------------------------------
PASTA_PROJETO = Path(__file__).parent      # a pasta onde este arquivo está
PASTA_BAGUNCA = PASTA_PROJETO / "bagunca"  # a pasta bagunçada que vamos criar

# A LISTA DE ARQUIVOS: cada item é (nome do arquivo, data de modificação).
# Repare na bagunça de propósito:
#   - nomes com espaço, acento, MAIÚSCULAS e extensões como .PDF e .JPG;
#   - nomes de clientes escritos de jeitos diferentes ("BETA", "Beta");
#   - DOIS arquivos que, depois de limpos, ficam com o MESMO nome
#     ("Relatório Mensal.xlsx" e "relatorio mensal.xlsx", no mesmo dia).
#     Serve para provar que o organizador NÃO sobrescreve ninguém.
ARQUIVOS = [
    ("Contrato Cliente Alfa.docx",          datetime(2026, 9, 2, 10, 15)),
    ("boleto alfa outubro.pdf",             datetime(2026, 10, 5, 8, 40)),
    ("NF 1023 - Beta Logística.pdf",        datetime(2026, 10, 7, 14, 5)),
    ("nota fiscal 1024 BETA.PDF",           datetime(2026, 11, 6, 16, 20)),
    ("Fatura Beta Nov.pdf",                 datetime(2026, 11, 10, 9, 0)),
    ("orcamento_gama_v2.pdf",               datetime(2026, 9, 18, 11, 30)),
    ("Orçamento Gama FINAL.pdf",            datetime(2026, 9, 19, 17, 45)),
    ("proposta comercial delta.pptx",       datetime(2026, 10, 21, 15, 10)),
    ("comprovante pagamento Delta.jpeg",    datetime(2026, 11, 3, 13, 25)),
    ("Relatório Mensal.xlsx",               datetime(2026, 11, 28, 18, 0)),
    ("relatorio mensal.xlsx",               datetime(2026, 11, 28, 18, 5)),
    ("planilha estoque.xls",                datetime(2026, 10, 14, 10, 0)),
    ("lista de presença.csv",               datetime(2026, 9, 25, 9, 15)),
    ("contatos_clientes.csv",               datetime(2026, 11, 12, 11, 0)),
    ("ata reunião.txt",                     datetime(2026, 10, 1, 16, 30)),
    ("notas.TXT",                           datetime(2026, 11, 20, 20, 10)),
    ("IMG_20261012_093015.jpg",             datetime(2026, 10, 12, 9, 30)),
    ("foto entrega caminhão.JPG",           datetime(2026, 11, 17, 7, 50)),
    ("Captura de tela 2026-11-03.png",      datetime(2026, 11, 3, 15, 2)),
    ("logo empresa.png",                    datetime(2026, 9, 9, 12, 0)),
    ("backup_documentos.zip",               datetime(2026, 11, 30, 23, 59)),
    ("arquivo_sem_extensao",                datetime(2026, 10, 30, 10, 10)),
]

# Arquivos que o organizador deve IGNORAR (para testar a segurança dele):
#   - um arquivo OCULTO (começa com ponto, como configurações do sistema);
#   - uma SUBPASTA antiga com um arquivo dentro. O organizador só mexe nos
#     arquivos "soltos" da pasta, nunca dentro de subpastas.
ARQUIVO_OCULTO = ".configuracao_oculta"
SUBPASTA_ANTIGA = "Pasta antiga"


# -----------------------------------------------------------------------------
# FUNÇÕES
# -----------------------------------------------------------------------------
def criar_arquivo(caminho, data):
    """Cria um arquivo de exemplo e 'carimba' a data de modificação nele."""
    # write_text cria o arquivo (ou substitui) com este texto dentro.
    caminho.write_text(
        f"Arquivo FICTÍCIO de exemplo: {caminho.name}\n"
        "Criado por gerar_dados.py para testar o organizador.\n",
        encoding="utf-8",
    )
    # timestamp() transforma a data num número de segundos (é assim que o
    # sistema guarda datas). os.utime(caminho, (acesso, modificacao))
    # muda as datas do arquivo. Usamos a mesma data para as duas.
    segundos = data.timestamp()
    os.utime(caminho, (segundos, segundos))


def main():
    # 1. Se já existe uma bagunca/ antiga, apaga SÓ ela para começar do zero.
    #    (Segurança: apagamos um caminho fixo, dentro da pasta do projeto.)
    if PASTA_BAGUNCA.exists():
        shutil.rmtree(PASTA_BAGUNCA)

    # 2. Cria a pasta vazia. parents=True cria as pastas "do caminho" se
    #    faltarem; exist_ok=True não reclama se ela já existir.
    PASTA_BAGUNCA.mkdir(parents=True, exist_ok=True)

    # 3. Cria cada arquivo da lista, com a sua data.
    #    "for nome, data in ARQUIVOS" -> para cada par (nome, data) da lista...
    for nome, data in ARQUIVOS:
        criar_arquivo(PASTA_BAGUNCA / nome, data)

    # 4. Cria os itens que devem ser IGNORADOS.
    criar_arquivo(PASTA_BAGUNCA / ARQUIVO_OCULTO, datetime(2026, 9, 1, 8, 0))
    subpasta = PASTA_BAGUNCA / SUBPASTA_ANTIGA
    subpasta.mkdir()
    criar_arquivo(subpasta / "documento antigo.pdf", datetime(2025, 12, 15, 10, 0))

    # 5. Avisa o que foi feito.
    print(f"🗂️  Pasta bagunçada criada em: {PASTA_BAGUNCA}")
    print(f"   {len(ARQUIVOS)} arquivos soltos para organizar")
    print(f"   + 1 arquivo oculto e 1 subpasta (que devem ser ignorados)")
    print("Agora rode:  python organizar_arquivos.py")


# Este "if" garante que main() só roda quando executamos ESTE arquivo
# diretamente (python gerar_dados.py), e não quando ele é importado.
if __name__ == "__main__":
    main()
