# =============================================================================
# controle_estoque.py
# -----------------------------------------------------------------------------
# O QUE ESTE ARQUIVO FAZ?
# Controla o estoque de um almoxarifado guardado num banco de dados SQLite:
#   - registra ENTRADAS (chegou mercadoria) e SAÍDAS (saiu mercadoria);
#   - mostra a lista de produtos e o HISTÓRICO de movimentações;
#   - aponta os produtos ABAIXO DO ESTOQUE MÍNIMO;
#   - monta um E-MAIL DE ALERTA para o comprador, com a sugestão de compra.
#
# ANALOGIA: pense no almoxarife de uma empresa com um caderno.
#   - A tabela "produtos" é a prateleira: quanto tem de cada coisa agora.
#   - A tabela "movimentacoes" é o caderno: cada linha diz o que entrou ou
#     saiu, quando e por quê. Nada é apagado, só acrescentado.
#   - O estoque mínimo é a luz da reserva do carro: acendeu, é hora de
#     abastecer (comprar). O alerta por e-mail é o almoxarife ligando para o
#     comprador antes que a prateleira fique vazia.
#
# COMO USAR (digite no terminal, dentro da pasta do projeto):
#   python controle_estoque.py listar                  -> todos os produtos
#   python controle_estoque.py entrada CX-002 100      -> chegaram 100 unidades
#   python controle_estoque.py saida FT-010 15         -> saíram 15 unidades
#   python controle_estoque.py historico               -> últimas movimentações
#   python controle_estoque.py alertas                 -> só os que estão abaixo do mínimo
#   python controle_estoque.py alerta-email            -> MODO TESTE: mostra o e-mail, não envia
#   python controle_estoque.py alerta-email --enviar   -> envia de verdade (usa o .env)
#
# Por que o e-mail começa em modo teste? Porque e-mail enviado NÃO tem
# "desfazer". Primeiro a gente confere; depois envia.
# =============================================================================

# --- Ferramentas da biblioteca padrão (já vêm com o Python) ---

# argparse -> lê os "comandos" digitados no terminal (listar, entrada, saida...).
# É como o cardápio de um restaurante: define o que pode ser pedido e como.
import argparse

# os -> ler as "variáveis de ambiente": configurações guardadas FORA do
# código (como a senha do e-mail).
import os

# smtplib -> o "carteiro": conecta no servidor de e-mail e entrega a mensagem.
import smtplib

# sqlite3 -> o banco de dados que mora num único arquivo (dados/estoque.db).
import sqlite3

# sys -> encerrar o programa com um código de erro (sys.exit).
import sys

# datetime -> data e hora atuais (para anotar QUANDO cada movimentação aconteceu).
from datetime import datetime

# EmailMessage -> o "envelope" do e-mail: remetente, destinatário, assunto e texto.
from email.message import EmailMessage

# formataddr -> monta o remetente bonito: "Almoxarifado <x@y.com>".
from email.utils import formataddr

# Path -> lidar com caminhos de pastas e arquivos em qualquer sistema.
from pathlib import Path

# --- Bibliotecas externas (instaladas pelo requirements.txt) ---

# pandas -> transforma o resultado do banco numa TABELA fácil de filtrar,
# calcular e mostrar. Pense num Excel que obedece a comandos.
import pandas as pd

# load_dotenv -> lê o arquivo .env (onde ficam as senhas). Se a biblioteca
# não estiver instalada, o programa continua: o modo teste não precisa dela.
try:
    from dotenv import load_dotenv
except ImportError:
    load_dotenv = None


# -----------------------------------------------------------------------------
# CONFIGURAÇÕES (caminhos dos arquivos)
# -----------------------------------------------------------------------------
PASTA_PROJETO = Path(__file__).parent
ARQUIVO_BANCO = PASTA_PROJETO / "dados" / "estoque.db"
PASTA_ALERTAS = PASTA_PROJETO / "alertas"   # prévias dos e-mails ficam aqui

# Quanto queremos ter depois de comprar: o DOBRO do estoque mínimo.
# Ex.: mínimo 100 e temos 60 -> sugerimos comprar 140 (para chegar a 200).
FATOR_REPOSICAO = 2


# =============================================================================
# ERROS "DO NEGÓCIO"
# =============================================================================
# Criamos o nosso próprio tipo de erro. Assim separamos dois casos:
#   - ErroEstoque: o USUÁRIO pediu algo impossível (produto que não existe,
#     quantidade negativa...). Mostramos uma mensagem clara e pronto.
#   - Qualquer outro erro: é um problema inesperado (bug, disco cheio...).
# É como a diferença entre "o cliente pediu um prato que não está no
# cardápio" e "a cozinha pegou fogo".
class ErroEstoque(Exception):
    """Erro causado por um pedido inválido (mensagem pensada para o usuário)."""


# =============================================================================
# ETAPA 1: ABRIR O BANCO DE DADOS
# =============================================================================
def conectar():
    """Abre o banco de dados e devolve a 'conexão' (o canal de conversa com ele)."""

    # Se o arquivo não existe, sqlite3.connect criaria um banco VAZIO sem
    # avisar. Melhor parar e explicar o que fazer.
    if not ARQUIVO_BANCO.exists():
        raise ErroEstoque(
            f"Banco de dados não encontrado em {ARQUIVO_BANCO.relative_to(PASTA_PROJETO)}.\n"
            "   Crie o banco de exemplo com: python gerar_dados.py"
        )

    conexao = sqlite3.connect(ARQUIVO_BANCO)

    # Liga a conferência de "chaves estrangeiras": o banco recusa
    # movimentação de um SKU que não está na tabela de produtos.
    conexao.execute("PRAGMA foreign_keys = ON")

    # row_factory = sqlite3.Row faz cada linha se comportar como um
    # dicionário: linha["quantidade"] em vez de linha[4] (mais legível).
    conexao.row_factory = sqlite3.Row
    return conexao


# =============================================================================
# ETAPA 2: VALIDAR O QUE O USUÁRIO DIGITOU
# =============================================================================
def validar_quantidade(texto):
    """Transforma o texto digitado num número inteiro maior que zero."""

    # Tudo o que vem do terminal chega como TEXTO ("15", "-3", "dez").
    # int() tenta converter; se não for um número inteiro, dá ValueError.
    try:
        quantidade = int(texto)
    except ValueError:
        raise ErroEstoque(
            f'Quantidade inválida: "{texto}". Digite um número inteiro, como 10.'
        )

    # Quantidade zero ou negativa não faz sentido: para tirar do estoque,
    # use o comando "saida" (e não uma entrada negativa).
    if quantidade <= 0:
        raise ErroEstoque(
            f"Quantidade inválida: {quantidade}. Ela precisa ser maior que zero.\n"
            '   Para tirar produtos do estoque, use o comando "saida".'
        )
    return quantidade


def buscar_produto(conexao, sku):
    """Procura um produto pelo SKU. Se não existir, explica o erro."""

    # O "?" é um espaço em branco que o sqlite3 preenche com segurança.
    # fetchone() pega UMA linha do resultado (ou None, se não achou nada).
    produto = conexao.execute(
        "SELECT * FROM produtos WHERE sku = ?", (sku,)
    ).fetchone()

    if produto is None:
        raise ErroEstoque(
            f'Produto "{sku}" não existe no cadastro.\n'
            "   Veja os SKUs disponíveis com: python controle_estoque.py listar"
        )
    return produto


# =============================================================================
# ETAPA 3: REGISTRAR ENTRADAS E SAÍDAS
# =============================================================================
def movimentar(sku, texto_quantidade, tipo, observacao=""):
    """Registra uma entrada ou saída e atualiza a quantidade do produto."""

    # .strip() tira espaços; .upper() deixa maiúsculo ("ft-010" vira "FT-010").
    sku = sku.strip().upper()
    quantidade = validar_quantidade(texto_quantidade)

    conexao = conectar()
    try:
        produto = buscar_produto(conexao, sku)
        antes = produto["quantidade"]

        # Entrada SOMA; saída SUBTRAI.
        if tipo == "entrada":
            depois = antes + quantidade
        else:
            depois = antes - quantidade
            # Não dá para tirar da prateleira mais do que tem nela.
            if depois < 0:
                raise ErroEstoque(
                    f"Saída maior que o estoque: você pediu {quantidade} de "
                    f'"{produto["nome"]}" ({sku}), mas só há {antes} em estoque.\n'
                    "   Nada foi alterado."
                )

        # "with conexao" abre uma TRANSAÇÃO: as duas alterações abaixo
        # acontecem JUNTAS ou nenhuma acontece (se der erro no meio, o banco
        # desfaz tudo). Como uma transferência bancária: o dinheiro não pode
        # sair de uma conta sem chegar na outra.
        with conexao:
            conexao.execute(
                "UPDATE produtos SET quantidade = ? WHERE sku = ?", (depois, sku)
            )
            conexao.execute(
                "INSERT INTO movimentacoes (data_hora, sku, tipo, quantidade, observacao)"
                " VALUES (?, ?, ?, ?, ?)",
                (datetime.now().strftime("%Y-%m-%d %H:%M"), sku, tipo,
                 quantidade, observacao),
            )
    finally:
        # "finally" roda SEMPRE, com ou sem erro: fechamos o banco.
        conexao.close()

    sinal = "+" if tipo == "entrada" else "-"
    nome_tipo = "Entrada" if tipo == "entrada" else "Saída"   # com acento na tela
    print(f'✅ {nome_tipo} registrada: {sinal}{quantidade} "{produto["nome"]}" ({sku})')
    print(f"   Estoque: {antes} -> {depois}  (mínimo: {produto['estoque_minimo']})")

    # Aviso na hora, se esta movimentação fez o produto cair abaixo do mínimo.
    if depois < produto["estoque_minimo"]:
        print("⚠️  Este produto está ABAIXO DO MÍNIMO. "
              "Veja o alerta com: python controle_estoque.py alerta-email")


# =============================================================================
# ETAPA 4: CONSULTAR O ESTOQUE (com pandas)
# =============================================================================
def ler_produtos():
    """Lê a tabela de produtos e devolve uma tabela do pandas (DataFrame)."""
    conexao = conectar()
    try:
        # read_sql_query roda o comando SQL e já devolve uma tabela pronta.
        tabela = pd.read_sql_query("SELECT * FROM produtos ORDER BY sku", conexao)
    finally:
        conexao.close()

    # Colunas calculadas: o pandas faz a conta para TODAS as linhas de uma vez,
    # como arrastar uma fórmula no Excel.
    tabela["abaixo_minimo"] = tabela["quantidade"] < tabela["estoque_minimo"]
    tabela["comprar"] = (
        tabela["estoque_minimo"] * FATOR_REPOSICAO - tabela["quantidade"]
    ).where(tabela["abaixo_minimo"], 0)   # só sugere compra se está abaixo
    tabela["custo_compra"] = tabela["comprar"] * tabela["custo_unitario"]
    return tabela


def produtos_abaixo_do_minimo():
    """Filtra só os produtos abaixo do mínimo, do mais crítico para o menos."""
    tabela = ler_produtos()

    # tabela[condição] = "me mostre só as linhas onde a condição é verdadeira".
    abaixo = tabela[tabela["abaixo_minimo"]].copy()

    # "Cobertura" = quanto do mínimo ainda temos (0% = prateleira vazia).
    abaixo["cobertura"] = abaixo["quantidade"] / abaixo["estoque_minimo"]
    return abaixo.sort_values("cobertura")  # mais crítico primeiro


def dinheiro(valor):
    """Formata um número no padrão brasileiro: 1234.5 -> 'R$ 1.234,50'."""
    texto = f"{valor:,.2f}"                    # "1,234.50" (padrão americano)
    texto = texto.replace(",", "X").replace(".", ",").replace("X", ".")
    return f"R$ {texto}"


def listar():
    """Mostra todos os produtos com a situação de cada um."""
    tabela = ler_produtos()
    tabela["situacao"] = tabela["abaixo_minimo"].map(
        {True: "⚠️ ABAIXO", False: "OK"}
    )
    # Escolhemos e renomeamos só as colunas que interessam na tela.
    tela = tabela[["sku", "nome", "fornecedor", "quantidade",
                   "estoque_minimo", "situacao"]]
    tela.columns = ["SKU", "Produto", "Fornecedor", "Qtd", "Mínimo", "Situação"]
    print(tela.to_string(index=False))

    total = (tabela["quantidade"] * tabela["custo_unitario"]).sum()
    print(f"\n{len(tabela)} produtos | {int(tabela['abaixo_minimo'].sum())} abaixo do mínimo"
          f" | valor em estoque: {dinheiro(total)}")


def historico(sku=None, limite=15):
    """Mostra as últimas movimentações (de todos ou de um produto)."""
    conexao = conectar()
    try:
        # JOIN = juntar duas tabelas pela coluna em comum (o SKU), para
        # mostrar o NOME do produto ao lado de cada movimentação.
        comando = """
            SELECT m.data_hora, m.sku, p.nome, m.tipo, m.quantidade, m.observacao
            FROM movimentacoes AS m
            JOIN produtos AS p ON p.sku = m.sku
        """
        parametros = []
        if sku:
            sku = sku.strip().upper()
            buscar_produto(conexao, sku)   # confere se o produto existe
            comando += " WHERE m.sku = ?"
            parametros.append(sku)
        comando += " ORDER BY m.id DESC LIMIT ?"   # as mais recentes primeiro
        parametros.append(limite)
        tabela = pd.read_sql_query(comando, conexao, params=parametros)
    finally:
        conexao.close()

    if tabela.empty:
        print("Nenhuma movimentação registrada.")
        return
    tabela["quantidade"] = tabela.apply(
        lambda linha: f"+{linha['quantidade']}" if linha["tipo"] == "entrada"
        else f"-{linha['quantidade']}", axis=1)
    tabela.columns = ["Data/hora", "SKU", "Produto", "Tipo", "Qtd", "Observação"]
    print(tabela.to_string(index=False))


def mostrar_alertas():
    """Mostra na tela só os produtos abaixo do mínimo."""
    abaixo = produtos_abaixo_do_minimo()
    if abaixo.empty:
        print("✅ Nenhum produto abaixo do estoque mínimo.")
        return
    tela = abaixo[["sku", "nome", "quantidade", "estoque_minimo",
                   "comprar", "fornecedor"]].copy()
    tela.columns = ["SKU", "Produto", "Qtd", "Mínimo", "Comprar", "Fornecedor"]
    print(f"⚠️  {len(abaixo)} produto(s) abaixo do estoque mínimo:\n")
    print(tela.to_string(index=False))
    print(f"\nCusto estimado da reposição: {dinheiro(abaixo['custo_compra'].sum())}")


# =============================================================================
# ETAPA 5: MONTAR E ENVIAR O E-MAIL DE ALERTA
# =============================================================================
def carregar_configuracoes():
    """Lê as configurações do e-mail do arquivo .env (nunca do código!)."""

    # A senha fica num arquivo .env, que mora só no seu computador e NÃO vai
    # para o GitHub (está no .gitignore). Como a chave de casa: você não
    # cola ela na porta.
    if load_dotenv is not None:
        load_dotenv(PASTA_PROJETO / ".env")

    try:
        porta = int(os.getenv("SMTP_PORTA", "587"))
    except ValueError:
        raise ErroEstoque("SMTP_PORTA no arquivo .env precisa ser um número, como 587.")

    return {
        "host": os.getenv("SMTP_HOST", ""),
        "porta": porta,
        "tls": os.getenv("SMTP_TLS", "sim").strip().lower() == "sim",
        "usuario": os.getenv("SMTP_USUARIO", ""),
        "senha": os.getenv("SMTP_SENHA", ""),
        "remetente_nome": os.getenv("REMETENTE_NOME", "Almoxarifado"),
        "remetente_email": os.getenv("REMETENTE_EMAIL", "almoxarifado@example.com"),
        "destinatario": os.getenv("ALERTA_PARA", "compras@example.com"),
    }


def montar_email(abaixo, config):
    """Monta o e-mail de alerta (o 'envelope' com o texto dentro)."""
    hoje = datetime.now().strftime("%d/%m/%Y")

    # Montamos o texto linha por linha numa lista e juntamos no final.
    linhas = [
        "Olá, equipe de Compras!",
        "",
        f"Em {hoje}, {len(abaixo)} produto(s) estão abaixo do estoque mínimo:",
        "",
    ]
    # iterrows() percorre a tabela uma linha de cada vez.
    for _, item in abaixo.iterrows():
        linhas.append(
            f"- {item['sku']} | {item['nome']}: tem {item['quantidade']}, "
            f"mínimo {item['estoque_minimo']}. Sugestão: comprar {item['comprar']} "
            f"({dinheiro(item['custo_compra'])}) de {item['fornecedor']}."
        )
    linhas += [
        "",
        f"Custo estimado da reposição: {dinheiro(abaixo['custo_compra'].sum())}",
        f"(Sugestão calculada para voltar a {FATOR_REPOSICAO}x o estoque mínimo.)",
        "",
        "Mensagem automática do controle de estoque.",
    ]

    email = EmailMessage()
    email["Subject"] = f"[Alerta de estoque] {len(abaixo)} produto(s) abaixo do mínimo"
    email["From"] = formataddr((config["remetente_nome"], config["remetente_email"]))
    email["To"] = config["destinatario"]
    email.set_content("\n".join(linhas))
    return email


def enviar(email, config):
    """Entrega o e-mail pelo servidor SMTP configurado no .env."""
    if not config["host"]:
        raise ErroEstoque(
            "Servidor de e-mail não configurado.\n"
            "   Copie .env.example para .env e preencha SMTP_HOST, SMTP_USUARIO etc."
        )
    try:
        # "with" fecha a conexão com o servidor sozinho no final.
        with smtplib.SMTP(config["host"], config["porta"], timeout=30) as servidor:
            if config["tls"]:
                servidor.starttls()   # liga a criptografia (ninguém no caminho lê a senha)
            if config["usuario"]:
                servidor.login(config["usuario"], config["senha"])
            servidor.send_message(email)
    except smtplib.SMTPAuthenticationError:
        raise ErroEstoque("O servidor recusou o login. Confira SMTP_USUARIO e SMTP_SENHA no .env.")
    except (OSError, smtplib.SMTPException) as erro:
        raise ErroEstoque(
            f"Não foi possível enviar o e-mail: {erro}\n"
            "   Confira SMTP_HOST, SMTP_PORTA e SMTP_TLS no arquivo .env e a sua internet."
        )


def alerta_email(enviar_de_verdade=False):
    """Monta o alerta; no modo teste só mostra e salva uma prévia."""
    abaixo = produtos_abaixo_do_minimo()
    if abaixo.empty:
        print("✅ Nenhum produto abaixo do mínimo. Nenhum alerta para enviar.")
        return

    config = carregar_configuracoes()
    email = montar_email(abaixo, config)

    # Salvamos SEMPRE uma cópia do e-mail (.eml abre no Outlook/Thunderbird).
    PASTA_ALERTAS.mkdir(exist_ok=True)
    arquivo = PASTA_ALERTAS / f"alerta_{datetime.now():%Y-%m-%d_%H%M%S}.eml"
    arquivo.write_bytes(bytes(email))

    if not enviar_de_verdade:
        print("🧪 MODO TESTE: o e-mail abaixo NÃO foi enviado.\n")
        print(f"Para:    {email['To']}")
        print(f"Assunto: {email['Subject']}")
        print("-" * 70)
        print(email.get_content())
        print("-" * 70)
        print(f"Prévia salva em {arquivo.relative_to(PASTA_PROJETO)}")
        print("Para enviar de verdade: python controle_estoque.py alerta-email --enviar")
        return

    enviar(email, config)
    print(f"📧 Alerta enviado para {email['To']} ({len(abaixo)} produto(s)).")
    print(f"Cópia salva em {arquivo.relative_to(PASTA_PROJETO)}")


# =============================================================================
# ETAPA 6: LER O COMANDO DIGITADO E EXECUTAR
# =============================================================================
def ler_comando():
    """Define os comandos aceitos (o 'cardápio') e lê o que foi digitado."""
    leitor = argparse.ArgumentParser(
        description="Controle de estoque com alerta de estoque mínimo."
    )
    # "subparsers" = vários comandos dentro do mesmo programa, como o git
    # (git add, git commit...). Cada um tem as suas próprias opções.
    comandos = leitor.add_subparsers(dest="comando", required=True,
                                     metavar="comando")

    comandos.add_parser("listar", help="mostra todos os produtos")
    comandos.add_parser("alertas", help="mostra só os produtos abaixo do mínimo")

    for tipo, ajuda in (("entrada", "registra mercadoria que CHEGOU"),
                        ("saida", "registra mercadoria que SAIU")):
        sub = comandos.add_parser(tipo, help=ajuda)
        sub.add_argument("sku", help="código do produto, ex.: CX-002")
        # A quantidade chega como texto: nós mesmos validamos, para dar
        # uma mensagem de erro em português e bem clara.
        sub.add_argument("quantidade", help="número inteiro maior que zero")
        sub.add_argument("--obs", default="", help="observação, ex.: 'NF 1234'")

    sub = comandos.add_parser("historico", help="mostra as últimas movimentações")
    sub.add_argument("sku", nargs="?", help="(opcional) só deste produto")

    sub = comandos.add_parser("alerta-email",
                              help="monta o e-mail de alerta (modo teste por padrão)")
    sub.add_argument("--enviar", action="store_true",
                     help="envia de verdade, usando o arquivo .env")
    return leitor.parse_args()


def main():
    opcoes = ler_comando()
    try:
        if opcoes.comando == "listar":
            listar()
        elif opcoes.comando == "alertas":
            mostrar_alertas()
        elif opcoes.comando in ("entrada", "saida"):
            movimentar(opcoes.sku, opcoes.quantidade, opcoes.comando, opcoes.obs)
        elif opcoes.comando == "historico":
            historico(opcoes.sku)
        elif opcoes.comando == "alerta-email":
            alerta_email(opcoes.enviar)
    except ErroEstoque as erro:
        # Erro "do negócio": mensagem clara, sem aquele texto técnico enorme.
        print(f"❌ {erro}")
        sys.exit(1)   # código 1 = "terminou com erro" (útil para automações)
    except sqlite3.Error as erro:
        print(f"❌ Problema no banco de dados: {erro}\n"
              "   Se o banco estiver corrompido, recrie com: python gerar_dados.py")
        sys.exit(1)


# Só roda o main() se este arquivo for executado diretamente
# (e não quando for importado por outro arquivo).
if __name__ == "__main__":
    main()
