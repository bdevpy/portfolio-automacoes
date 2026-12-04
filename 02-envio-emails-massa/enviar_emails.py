# =============================================================================
# enviar_emails.py
# -----------------------------------------------------------------------------
# O QUE ESTE ARQUIVO FAZ?
# Lê uma lista de clientes (CSV) e envia para CADA UM um e-mail de cobrança
# PERSONALIZADO (com o nome, valor e vencimento dele) e com a FATURA EM PDF
# anexada. No final, gera um relatório dizendo o que foi enviado e o que falhou.
#
# ANALOGIA: pense numa "mala direta" feita por um carteiro muito organizado.
#   - A lista de clientes é o caderno de endereços.
#   - O modelo de e-mail é uma carta com espaços em branco ("Olá, ____!").
#   - Para cada cliente, o carteiro preenche os espaços, coloca a fatura
#     dentro do envelope, confere o endereço e entrega no correio (servidor SMTP).
#   - No fim, ele entrega um recibo: "8 entregues, 2 com problema".
#
# DOIS MODOS DE USO:
#   python enviar_emails.py            -> MODO TESTE (padrão): só MOSTRA os
#                                         e-mails na tela e salva uma prévia.
#                                         Nada é enviado. Não precisa de conta.
#   python enviar_emails.py --enviar   -> MODO REAL: envia de verdade, usando
#                                         as configurações do arquivo .env
#
# Por que o modo teste é o padrão? Porque e-mail enviado NÃO tem "desfazer".
# É como um ensaio antes da peça: primeiro conferimos tudo, depois enviamos.
# =============================================================================

# --- Ferramentas da biblioteca padrão (já vêm com o Python, não precisa instalar) ---

# csv -> ler e escrever arquivos CSV (planilhas em formato texto).
import csv

# os -> conversar com o sistema operacional. Usamos para ler "variáveis de
# ambiente": configurações guardadas FORA do código (como senhas).
import os

# smtplib -> o "carteiro": conecta no servidor de e-mail e entrega as mensagens.
# SMTP = Simple Mail Transfer Protocol, o "idioma" que servidores de e-mail falam.
import smtplib

# sys -> ler o que foi digitado no terminal (ex.: --enviar) e encerrar o programa.
import sys

# time -> fazer pausas (time.sleep) entre um envio e outro.
import time

# datetime -> pegar a data e hora atuais (para o nome do relatório).
from datetime import datetime

# EmailMessage -> o "envelope": guarda remetente, destinatário, assunto, texto e anexos.
from email.message import EmailMessage

# formataddr -> monta o remetente no formato bonito: "Equipe Financeira <x@y.com>".
from email.utils import formataddr

# Path -> lidar com caminhos de pastas e arquivos em qualquer sistema.
from pathlib import Path

# Template -> o "formulário com espaços em branco". Troca $nome pelo nome real.
from string import Template

# --- Biblioteca externa (instalada pelo requirements.txt) ---
# load_dotenv -> lê o arquivo .env e coloca cada linha dele nas variáveis de ambiente.
# Se a biblioteca não estiver instalada, o programa continua (o modo teste não precisa dela).
try:
    from dotenv import load_dotenv
except ImportError:
    load_dotenv = None


# -----------------------------------------------------------------------------
# CONFIGURAÇÕES (caminhos dos arquivos)
# -----------------------------------------------------------------------------
PASTA_PROJETO = Path(__file__).parent
ARQUIVO_CLIENTES = PASTA_PROJETO / "dados" / "clientes.csv"
ARQUIVO_MODELO = PASTA_PROJETO / "modelos" / "cobranca.txt"
PASTA_ANEXOS = PASTA_PROJETO / "anexos"
PASTA_PREVIAS = PASTA_PROJETO / "previas"        # e-mails de teste (.eml) ficam aqui
PASTA_RELATORIOS = PASTA_PROJETO / "relatorios"  # relatório de envios fica aqui

# Colunas que o CSV de clientes PRECISA ter.
COLUNAS_OBRIGATORIAS = {"nome", "empresa", "email", "numero_fatura",
                        "descricao", "valor", "vencimento", "anexo"}


# =============================================================================
# ETAPA 1: CARREGAR AS CONFIGURAÇÕES DO SERVIDOR (sem senha no código!)
# =============================================================================
def carregar_configuracoes():
    """Lê as configurações do servidor de e-mail a partir do arquivo .env."""

    # Por que não escrever a senha direto no código?
    # Porque o código vai para o GitHub, e o mundo inteiro pode ler.
    # A senha fica num arquivo .env, que mora só no seu computador
    # (como a chave de casa: você não cola ela na porta).
    if load_dotenv is not None:
        load_dotenv(PASTA_PROJETO / ".env")

    # os.getenv("NOME", "padrão") -> "me dê o valor de NOME; se não existir, use o padrão".
    return {
        "host": os.getenv("SMTP_HOST", ""),
        "porta": int(os.getenv("SMTP_PORTA", "587")),   # int() transforma "587" (texto) em 587 (número)
        "tls": os.getenv("SMTP_TLS", "sim").lower() == "sim",  # vira True ou False
        "usuario": os.getenv("SMTP_USUARIO", ""),
        "senha": os.getenv("SMTP_SENHA", ""),
        "remetente_nome": os.getenv("REMETENTE_NOME", "Equipe Financeira"),
        "remetente_email": os.getenv("REMETENTE_EMAIL", "financeiro@example.com"),
        "pausa": float(os.getenv("PAUSA_SEGUNDOS", "1")),
    }


# =============================================================================
# ETAPA 2: LER A LISTA DE CLIENTES E O MODELO DO E-MAIL
# =============================================================================
def ler_clientes(caminho):
    """Lê o CSV e devolve uma LISTA de clientes (cada cliente é um dicionário)."""

    # "with open(...)" abre o arquivo e FECHA sozinho no final (como uma porta com mola).
    with open(caminho, encoding="utf-8", newline="") as arquivo:
        # DictReader lê cada linha como um dicionário: {"nome": "Ana", "email": "..."}
        leitor = csv.DictReader(arquivo)

        # Conferência: o arquivo tem todas as colunas que precisamos?
        faltando = COLUNAS_OBRIGATORIAS - set(leitor.fieldnames or [])
        if faltando:
            raise ValueError(f"O CSV não tem as colunas: {sorted(faltando)}")

        return list(leitor)  # transforma as linhas em uma lista


def ler_modelo(caminho):
    """Lê o modelo e separa o ASSUNTO (1ª linha) do CORPO (o resto)."""
    texto = caminho.read_text(encoding="utf-8")

    # split("\n", 1) corta o texto em 2 pedaços, no PRIMEIRO "Enter".
    primeira_linha, corpo = texto.split("\n", 1)

    # A 1ª linha é "Assunto: ...". Tiramos a palavra "Assunto:" e os espaços.
    assunto = primeira_linha.replace("Assunto:", "", 1).strip()

    # Template = um texto com "espaços em branco" marcados com $ (ex.: $nome).
    return Template(assunto), Template(corpo)


# =============================================================================
# ETAPA 3: CONFERIR CADA CLIENTE ANTES DE ENVIAR
# =============================================================================
def validar_cliente(cliente):
    """Devolve uma mensagem de problema, ou None se estiver tudo certo."""

    email = cliente["email"].strip()

    # Conferência simples de e-mail: tem exatamente um @ e um ponto depois dele?
    # (Não é perfeita, mas pega os erros de digitação mais comuns.)
    if email.count("@") != 1 or "." not in email.split("@")[1]:
        return f"e-mail inválido: '{email}'"

    # O PDF da fatura existe mesmo na pasta de anexos?
    if not (PASTA_ANEXOS / cliente["anexo"]).exists():
        return f"anexo não encontrado: '{cliente['anexo']}'"

    return None  # None = "nenhum problema"


# =============================================================================
# ETAPA 4: MONTAR O E-MAIL (preencher a carta e colocar no envelope)
# =============================================================================
def montar_email(cliente, modelo_assunto, modelo_corpo, config):
    """Cria o e-mail completo de UM cliente, já com o anexo."""

    mensagem = EmailMessage()  # um envelope vazio

    # substitute(cliente) troca cada $nome, $valor... pelo valor do cliente.
    # Se o modelo tiver um $campo que não existe no CSV, dá erro (e isso é bom:
    # melhor parar do que mandar "Olá, $nome!" para 500 pessoas).
    mensagem["Subject"] = modelo_assunto.substitute(cliente)
    mensagem["From"] = formataddr((config["remetente_nome"], config["remetente_email"]))
    mensagem["To"] = formataddr((cliente["nome"], cliente["email"].strip()))
    mensagem.set_content(modelo_corpo.substitute(cliente))  # o texto da carta

    # Anexar o PDF: lemos o arquivo em "bytes" (o conteúdo cru, como ele é no disco)
    # e dizemos o tipo dele: application/pdf.
    caminho_anexo = PASTA_ANEXOS / cliente["anexo"]
    mensagem.add_attachment(
        caminho_anexo.read_bytes(),
        maintype="application",
        subtype="pdf",
        filename=caminho_anexo.name,
    )
    return mensagem


# =============================================================================
# ETAPA 5: ENVIAR (ou só mostrar, no modo teste)
# =============================================================================
def conectar_servidor(config):
    """Abre a conexão com o servidor de e-mail e faz login, se necessário."""

    if not config["host"]:
        raise ValueError("SMTP_HOST está vazio. Copie .env.example para .env e preencha.")

    # Abre a conexão (como ligar para a agência dos correios).
    # timeout=30 -> se o servidor não responder em 30 segundos, desiste.
    servidor = smtplib.SMTP(config["host"], config["porta"], timeout=30)

    if config["tls"]:
        servidor.starttls()  # liga a criptografia: ninguém no caminho lê a senha

    if config["usuario"]:
        servidor.login(config["usuario"], config["senha"])

    return servidor


def mostrar_previa(mensagem, numero):
    """Modo teste: imprime o e-mail na tela e salva uma cópia .eml."""

    print("-" * 60)
    print(f"Para:    {mensagem['To']}")
    print(f"Assunto: {mensagem['Subject']}")
    # get_body() pega só o texto (sem o anexo). Mostramos as 2 primeiras linhas com texto.
    linhas = mensagem.get_body().get_content().strip().splitlines()
    for linha in [texto for texto in linhas if texto.strip()][:2]:
        print(f"         {linha}")
    anexos = [parte.get_filename() for parte in mensagem.iter_attachments()]
    print(f"Anexo:   {', '.join(anexos)}")

    # .eml é o formato padrão de e-mail: dá para abrir no Outlook ou Thunderbird
    # e ver exatamente como o cliente receberia.
    PASTA_PREVIAS.mkdir(exist_ok=True)
    (PASTA_PREVIAS / f"email_{numero:03d}.eml").write_bytes(mensagem.as_bytes())


# =============================================================================
# ETAPA 6: GUARDAR O "RECIBO" DOS ENVIOS
# =============================================================================
def salvar_relatorio(registros, modo):
    """Salva um CSV com o resultado de cada cliente (enviado, pulado ou erro)."""
    PASTA_RELATORIOS.mkdir(exist_ok=True)
    agora = datetime.now().strftime("%Y-%m-%d_%H%M%S")    # ex.: 2026-12-04_105530
    caminho = PASTA_RELATORIOS / f"envios_{modo}_{agora}.csv"

    with open(caminho, "w", encoding="utf-8", newline="") as arquivo:
        escritor = csv.DictWriter(arquivo, fieldnames=["cliente", "email", "fatura", "status", "detalhe"])
        escritor.writeheader()
        escritor.writerows(registros)
    return caminho


# =============================================================================
# PROGRAMA PRINCIPAL: junta todas as etapas, na ordem
# =============================================================================
def main():
    # "--enviar" in sys.argv -> a pessoa digitou --enviar no terminal? (True/False)
    modo_real = "--enviar" in sys.argv
    modo = "real" if modo_real else "teste"

    # Conferências iniciais: os arquivos existem?
    for arquivo in (ARQUIVO_CLIENTES, ARQUIVO_MODELO):
        if not arquivo.exists():
            print(f"❌ Arquivo não encontrado: {arquivo}")
            print("   Dica: rode primeiro  python gerar_dados.py")
            sys.exit(1)

    config = carregar_configuracoes()
    clientes = ler_clientes(ARQUIVO_CLIENTES)
    modelo_assunto, modelo_corpo = ler_modelo(ARQUIVO_MODELO)

    if modo_real:
        print(f"📨 MODO REAL: enviando {len(clientes)} e-mails via {config['host'] or '(servidor não configurado)'}...")
        # try/except = "tente fazer isso; se der erro, faça aquilo em vez de travar".
        try:
            servidor = conectar_servidor(config)
        except (OSError, smtplib.SMTPException, ValueError) as erro:
            print(f"❌ Não consegui conectar no servidor de e-mail: {erro}")
            sys.exit(1)
    else:
        print(f"🧪 MODO TESTE: nada será enviado. Mostrando {len(clientes)} e-mails.")
        servidor = None

    registros = []  # aqui vamos anotando o resultado de cada cliente

    # O coração da automação: repetir os mesmos passos para cada cliente.
    for numero, cliente in enumerate(clientes, start=1):
        registro = {"cliente": cliente["nome"], "email": cliente["email"],
                    "fatura": cliente["numero_fatura"], "status": "", "detalhe": ""}

        # 1) Conferir o cliente. Se tiver problema, anotamos e pulamos para o próximo.
        problema = validar_cliente(cliente)
        if problema:
            print(f"⚠️  Pulando {cliente['nome']}: {problema}")
            registro.update(status="pulado", detalhe=problema)
            registros.append(registro)
            continue  # "continue" = pula o resto e vai para o próximo cliente

        # 2) Montar o e-mail personalizado.
        mensagem = montar_email(cliente, modelo_assunto, modelo_corpo, config)

        # 3) Enviar (modo real) ou só mostrar (modo teste).
        if modo_real:
            try:
                servidor.send_message(mensagem)
                print(f"✅ Enviado para {cliente['nome']} <{cliente['email']}>")
                registro.update(status="enviado")
                time.sleep(config["pausa"])  # respira entre envios (evita bloqueio por spam)
            except smtplib.SMTPException as erro:
                # Um erro em UM cliente não derruba os outros: anotamos e seguimos.
                print(f"❌ Erro ao enviar para {cliente['nome']}: {erro}")
                registro.update(status="erro", detalhe=str(erro))
        else:
            mostrar_previa(mensagem, numero)
            registro.update(status="simulado", detalhe="modo teste: não enviado")

        registros.append(registro)

    if servidor is not None:
        servidor.quit()  # "desliga o telefone" com o servidor

    # Resumo final no terminal.
    caminho_relatorio = salvar_relatorio(registros, modo)
    contagem = {}
    for registro in registros:
        # get(chave, 0) -> valor atual ou 0 se ainda não existir. Depois soma 1.
        contagem[registro["status"]] = contagem.get(registro["status"], 0) + 1

    print("\n===== RESUMO =====")
    for status, quantidade in contagem.items():
        print(f"{status:<10} {quantidade}")
    print(f"\n📄 Relatório salvo em: {caminho_relatorio}")
    if not modo_real:
        print(f"👀 Prévias (.eml) salvas em: {PASTA_PREVIAS}")
        print("   Tudo certo? Configure o .env e rode:  python enviar_emails.py --enviar")


if __name__ == "__main__":
    main()
