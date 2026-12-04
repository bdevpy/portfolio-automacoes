# =============================================================================
# organizar_arquivos.py
# -----------------------------------------------------------------------------
# O QUE ESTE ARQUIVO FAZ?
# Arruma uma pasta bagunçada: dá um NOME PADRONIZADO a cada arquivo e o move
# para uma subpasta, separando por TIPO (Documentos, Planilhas, Imagens...),
# por DATA (2026-10, 2026-11...) ou por CLIENTE (Cliente Alfa, Beta...).
#
# ANALOGIA: pense num arquivista caprichoso arrumando uma mesa cheia de papéis.
#   - Ele olha cada papel solto em cima da mesa (não mexe nas gavetas).
#   - Escreve uma etiqueta padronizada: "2026-11-06_nota_fiscal_1024_beta.pdf".
#   - Coloca o papel na caixa certa ("Documentos", "Imagens"...).
#   - Se já existe um papel com a mesma etiqueta na caixa, ele NÃO joga o
#     antigo fora: põe "_2" na etiqueta do novo.
#   - Ele NUNCA rasga papel nenhum (o script nunca apaga arquivos).
#   - No fim, entrega um relatório: o que foi para onde (arquivo de log).
#
# SEGURANÇA EM PRIMEIRO LUGAR:
#   - Por padrão roda em MODO TESTE (simulação): só MOSTRA o que faria.
#     Nada é movido até você rodar com --executar.
#   - Só mexe em arquivos soltos DENTRO da pasta indicada. Ignora subpastas,
#     arquivos ocultos e atalhos (links).
#   - Recusa pastas perigosas, como a raiz do disco ou a sua pasta pessoal.
#
# COMO RODAR:
#   python gerar_dados.py                          (cria a pasta bagunca/)
#   python organizar_arquivos.py                   (TESTE, separando por tipo)
#   python organizar_arquivos.py --executar        (arruma de verdade)
#   python organizar_arquivos.py --modo data       (separa por mês)
#   python organizar_arquivos.py --modo cliente    (separa por cliente)
#   python organizar_arquivos.py --pasta "C:\Users\voce\Downloads"
# =============================================================================

# --- Ferramentas da biblioteca padrão (todas já vêm com o Python) ---

# argparse -> lê as "opções" digitadas no terminal (--executar, --modo...).
# É como o cardápio de um restaurante: define o que pode ser pedido.
import argparse

# csv -> grava o log (o "relatório do arquivista") numa planilha simples.
import csv

# os -> conversa com o sistema operacional. Usamos os.path.commonpath para
# conferir se um caminho está mesmo DENTRO da pasta permitida.
import os

# re -> "expressões regulares": encontrar padrões de texto. Aqui serve para
# trocar tudo o que não é letra ou número por "_".
import re

# shutil -> "shell utilities": mover arquivos (shutil.move).
import shutil

# sys -> encerrar o programa com uma mensagem quando algo essencial falha.
import sys

# unicodedata -> tirar os acentos ("Orçamento" -> "Orcamento").
import unicodedata

# datetime -> transformar a data do arquivo em algo legível (2026-11-06).
from datetime import datetime

# Path -> caminhos de pastas e arquivos que funcionam em qualquer sistema.
from pathlib import Path


# -----------------------------------------------------------------------------
# CONFIGURAÇÕES
# -----------------------------------------------------------------------------
PASTA_PROJETO = Path(__file__).parent
PASTA_PADRAO = PASTA_PROJETO / "bagunca"   # pasta usada se você não indicar outra
PASTA_LOGS = PASTA_PROJETO / "logs"        # onde ficam os relatórios (logs)

# MODO "tipo": qual caixa recebe cada EXTENSÃO (o final do nome: .pdf, .jpg...).
# É um dicionário: à esquerda a caixa, à direita as extensões que vão nela.
CATEGORIAS = {
    "Documentos":    [".pdf", ".doc", ".docx", ".txt", ".odt"],
    "Planilhas":     [".xls", ".xlsx", ".csv", ".ods"],
    "Imagens":       [".jpg", ".jpeg", ".png", ".gif", ".webp"],
    "Apresentacoes": [".ppt", ".pptx", ".odp"],
    "Compactados":   [".zip", ".rar", ".7z"],
}
CATEGORIA_OUTROS = "Outros"   # para extensões que não estão na lista acima

# MODO "cliente": se o nome do arquivo tiver a PALAVRA da esquerda, ele vai
# para a pasta da direita. (Clientes fictícios.)
CLIENTES = {
    "alfa":  "Cliente Alfa",
    "beta":  "Beta Logistica",
    "gama":  "Gama Comercio",
    "delta": "Delta Servicos",
}
SEM_CLIENTE = "Sem cliente"

# Os três jeitos de separar que o script aceita.
MODOS = ["tipo", "data", "cliente"]


# -----------------------------------------------------------------------------
# FUNÇÕES
# -----------------------------------------------------------------------------
def ler_opcoes():
    """Lê as opções digitadas no terminal e devolve um 'pacote' com elas."""
    leitor = argparse.ArgumentParser(
        description="Organiza os arquivos de uma pasta por tipo, data ou cliente."
    )
    # --pasta: qual pasta arrumar. Se não for informada, usa bagunca/.
    leitor.add_argument("--pasta", default=str(PASTA_PADRAO),
                        help="pasta a organizar (padrão: bagunca/)")
    # --modo: como separar. "choices" impede valores fora da lista.
    leitor.add_argument("--modo", choices=MODOS, default="tipo",
                        help="como separar: tipo, data ou cliente (padrão: tipo)")
    # --executar: é um "interruptor". Se aparecer, vale True; senão, False.
    leitor.add_argument("--executar", action="store_true",
                        help="move os arquivos de verdade (sem isso, só simula)")
    return leitor.parse_args()


def validar_pasta(texto_pasta):
    """Confere se a pasta existe e se é seguro mexer nela.

    Devolve o caminho COMPLETO e definitivo da pasta (resolve()), ou encerra
    o programa com uma mensagem clara.
    """
    # resolve() transforma "bagunca" ou "../x" no caminho completo e real.
    pasta = Path(texto_pasta).expanduser().resolve()

    if not pasta.exists():
        sys.exit(f"❌ A pasta não existe: {pasta}\n"
                 "   Dica: rode primeiro  python gerar_dados.py")
    if not pasta.is_dir():
        sys.exit(f"❌ Isso não é uma pasta: {pasta}")

    # Pastas PROIBIDAS: a raiz do disco (C:\ ou /), a sua pasta pessoal
    # e a própria pasta deste projeto (para não bagunçar o código!).
    # pasta.anchor é a "raiz" do caminho: "C:\" no Windows, "/" no Linux.
    proibidas = [Path(pasta.anchor), Path.home().resolve(), PASTA_PROJETO.resolve()]
    if pasta in proibidas:
        sys.exit(f"❌ Por segurança, não organizo esta pasta: {pasta}\n"
                 "   Escolha uma pasta mais específica (ex.: Downloads).")
    return pasta


def esta_dentro(caminho, pasta_raiz):
    """True se 'caminho' fica DENTRO de 'pasta_raiz' (a cerca de segurança).

    commonpath acha o "trecho em comum" de dois caminhos. Se o trecho em
    comum é a própria pasta_raiz, o caminho está dentro dela.
    """
    return os.path.commonpath([caminho.resolve(), pasta_raiz]) == str(pasta_raiz)


def listar_arquivos(pasta):
    """Devolve os arquivos SOLTOS da pasta que podem ser organizados."""
    arquivos = []
    # iterdir() percorre tudo o que está diretamente dentro da pasta.
    # sorted() deixa em ordem alfabética, para o resultado ser previsível.
    for item in sorted(pasta.iterdir()):
        if item.is_symlink():          # atalho/link: pode apontar para fora
            continue
        if not item.is_file():         # subpasta: não entramos nelas
            continue
        if item.name.startswith("."):  # arquivo oculto (config. do sistema)
            continue
        arquivos.append(item)
    return arquivos


def limpar_nome(texto):
    """Padroniza um nome: sem acentos, minúsculo e com '_' no lugar de espaços.

    Exemplo: "NF 1023 - Beta Logística" -> "nf_1023_beta_logistica"
    """
    # 1. Tirar acentos. normalize("NFKD") separa a letra do acento
    #    ("í" vira "i" + "´"); depois jogamos fora o que não é ASCII (o acento).
    sem_acento = unicodedata.normalize("NFKD", texto)
    sem_acento = sem_acento.encode("ascii", "ignore").decode("ascii")
    # 2. Tudo minúsculo.
    minusculo = sem_acento.lower()
    # 3. Qualquer sequência de caracteres que NÃO seja letra ou número
    #    ([^a-z0-9]+) vira um único "_".
    com_underline = re.sub(r"[^a-z0-9]+", "_", minusculo)
    # 4. Tira "_" sobrando no começo e no fim. Se sobrar nada, usa "sem_nome".
    return com_underline.strip("_") or "sem_nome"


def novo_nome(arquivo, data):
    """Monta o nome padronizado: AAAA-MM-DD_nome_limpo.extensao"""
    # stem   = o nome sem a extensão ("Fatura Beta Nov")
    # suffix = a extensão (".pdf"); lower() deixa ".PDF" igual a ".pdf"
    extensao = arquivo.suffix.lower()
    # strftime escreve a data no formato pedido: %Y ano, %m mês, %d dia.
    return f"{data.strftime('%Y-%m-%d')}_{limpar_nome(arquivo.stem)}{extensao}"


def escolher_subpasta(arquivo, nome_limpo, data, modo):
    """Decide em qual 'caixa' (subpasta) o arquivo vai, conforme o modo."""
    if modo == "tipo":
        extensao = arquivo.suffix.lower()
        # Procura a extensão em cada categoria do dicionário.
        for categoria, extensoes in CATEGORIAS.items():
            if extensao in extensoes:
                return categoria
        return CATEGORIA_OUTROS

    if modo == "data":
        return data.strftime("%Y-%m")          # ex.: "2026-11"

    # modo == "cliente": quebra o nome limpo em palavras ("_" separa) e
    # procura alguma palavra-chave de cliente entre elas.
    palavras = nome_limpo.split("_")
    for palavra_chave, pasta_cliente in CLIENTES.items():
        if palavra_chave in palavras:
            return pasta_cliente
    return SEM_CLIENTE


def caminho_livre(destino, ja_reservados):
    """Se o destino já estiver ocupado, acrescenta _2, _3... até achar um livre.

    'ja_reservados' guarda os destinos escolhidos NESTA execução. Assim, o
    modo teste mostra exatamente os mesmos nomes que o modo real usaria.
    """
    candidato = destino
    numero = 2
    while candidato.exists() or candidato in ja_reservados:
        # with_name troca só o nome final, mantendo a pasta.
        candidato = destino.with_name(f"{destino.stem}_{numero}{destino.suffix}")
        numero += 1
    return candidato


def salvar_log(registros, modo, executar):
    """Grava o relatório (o que foi para onde) num arquivo CSV em logs/."""
    PASTA_LOGS.mkdir(exist_ok=True)
    tipo = "execucao" if executar else "simulacao"
    agora = datetime.now().strftime("%Y-%m-%d_%H%M%S")
    caminho = PASTA_LOGS / f"{tipo}_{modo}_{agora}.csv"
    # newline="" evita linhas em branco extras no Windows.
    # utf-8-sig faz o Excel abrir os acentos corretamente.
    with open(caminho, "w", newline="", encoding="utf-8-sig") as arquivo_csv:
        escritor = csv.DictWriter(
            arquivo_csv,
            fieldnames=["arquivo_original", "novo_caminho", "situacao"],
            delimiter=";",                     # ";" é o separador do Excel brasileiro
        )
        escritor.writeheader()
        escritor.writerows(registros)
    return caminho


def main():
    opcoes = ler_opcoes()
    pasta = validar_pasta(opcoes.pasta)

    # Cabeçalho: deixa MUITO claro se é teste ou de verdade.
    if opcoes.executar:
        print("🚚 MODO REAL: os arquivos SERÃO movidos e renomeados.")
    else:
        print("🧪 MODO TESTE: nada será movido, só mostro o que eu faria.")
    print(f"📂 Pasta: {pasta}")
    print(f"🗃️  Separando por: {opcoes.modo}\n")

    arquivos = listar_arquivos(pasta)
    if not arquivos:
        print("✨ Nenhum arquivo solto para organizar. A pasta já está arrumada!")
        return

    registros = []        # linhas do log
    reservados = set()    # destinos já escolhidos nesta execução
    contagem = {}         # quantos arquivos foram para cada subpasta
    erros = 0
    renomeados_duplicados = 0

    for arquivo in arquivos:
        # st_mtime = data da ÚLTIMA MODIFICAÇÃO do arquivo, em segundos.
        # fromtimestamp transforma esses segundos numa data de verdade.
        data = datetime.fromtimestamp(arquivo.stat().st_mtime)
        nome = novo_nome(arquivo, data)
        subpasta = escolher_subpasta(arquivo, Path(nome).stem, data, opcoes.modo)
        destino = caminho_livre(pasta / subpasta / nome, reservados)

        # CERCA DE SEGURANÇA: o destino PRECISA ficar dentro da pasta.
        if not esta_dentro(destino, pasta):
            print(f"  ⛔ {arquivo.name}: destino fora da pasta, ignorado")
            erros += 1
            continue

        reservados.add(destino)
        # relative_to mostra o caminho "a partir da pasta" (mais curto).
        destino_curto = destino.relative_to(pasta)
        if destino.name != nome:
            renomeados_duplicados += 1

        if opcoes.executar:
            try:
                destino.parent.mkdir(exist_ok=True)   # cria a caixa, se faltar
                # Última checagem logo antes de mover: nunca sobrescrever.
                if destino.exists():
                    raise FileExistsError("já existe um arquivo com esse nome")
                shutil.move(str(arquivo), str(destino))
                situacao = "movido"
            except OSError as erro:
                # Um arquivo com problema (aberto em outro programa, sem
                # permissão...) não para o resto: anota e segue.
                situacao = f"erro: {erro}"
                erros += 1
                print(f"  ❌ {arquivo.name}: {erro}")
                registros.append({"arquivo_original": arquivo.name,
                                  "novo_caminho": str(destino_curto),
                                  "situacao": situacao})
                continue
        else:
            situacao = "simulado"

        print(f"  {'✅' if opcoes.executar else '➡️ '} {arquivo.name}")
        print(f"      -> {destino_curto}")
        registros.append({"arquivo_original": arquivo.name,
                          "novo_caminho": str(destino_curto),
                          "situacao": situacao})
        # get(subpasta, 0) -> o valor atual (ou 0, se ainda não existe) + 1.
        contagem[subpasta] = contagem.get(subpasta, 0) + 1

    caminho_log = salvar_log(registros, opcoes.modo, opcoes.executar)

    # --- Resumo final ---
    print("\n===== RESUMO =====")
    verbo = "Organizados" if opcoes.executar else "Seriam organizados"
    print(f"Arquivos encontrados: {len(arquivos)}")
    print(f"{verbo}: {sum(contagem.values())}")
    for subpasta, quantidade in sorted(contagem.items()):
        print(f"   📁 {subpasta:<16} {quantidade}")
    if renomeados_duplicados:
        print(f"🔁 Nomes repetidos resolvidos com _2, _3...: {renomeados_duplicados}")
    if erros:
        print(f"❌ Com erro (não movidos): {erros}")
    print("🗑️  Arquivos apagados: 0 (este script nunca apaga nada)")
    # relative_to mostra só "logs/arquivo.csv" (mais curto e fácil de achar).
    print(f"📝 Log salvo em: {caminho_log.relative_to(PASTA_PROJETO)}")
    if not opcoes.executar:
        print("\n   Tudo certo? Rode de verdade com:")
        print(f"   python organizar_arquivos.py --modo {opcoes.modo} --executar")


if __name__ == "__main__":
    main()
