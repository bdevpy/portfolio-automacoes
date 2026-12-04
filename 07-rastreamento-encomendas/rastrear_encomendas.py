# =============================================================================
# rastrear_encomendas.py
# -----------------------------------------------------------------------------
# O QUE ESTE ARQUIVO FAZ?
# Lê a planilha de encomendas da empresa, pergunta à API da transportadora
# onde está cada uma e ATUALIZA A PRÓPRIA PLANILHA com:
#   - o status atual ("Em trânsito", "Saiu para entrega", "Entregue"...);
#   - onde a encomenda está e quando foi a última movimentação;
#   - a SITUAÇÃO: no prazo, ATRASADA (em vermelho), entregue, ou erro;
#   - quantos dias de atraso.
#
# ANALOGIA: imagine um funcionário que, toda manhã, pega a lista de pedidos
# enviados, liga para a transportadora pedido por pedido ("onde está o
# TX100000017BR?") e anota as respostas na planilha, pintando de vermelho os
# atrasados. Este robô faz exatamente isso, em segundos.
#
# E QUANDO A LIGAÇÃO DÁ PROBLEMA?
#   - Código digitado errado      -> nem liga; anota "código inválido".
#   - Transportadora não conhece  -> anota "código não encontrado".
#   - Linha ocupada / instável    -> espera um pouco e liga de novo (até 3 vezes).
#   - Ninguém atende (timeout)    -> desiste depois de alguns segundos e tenta de novo.
#   - Transportadora fora do ar   -> para tudo e explica o que fazer,
#                                    sem estragar o que já estava na planilha.
#
# COMO USAR (digite no terminal, dentro da pasta do projeto):
#   python rastrear_encomendas.py                 -> usa a API SIMULADA (padrão)
#   python rastrear_encomendas.py --api URL       -> usa outra API (ex.: a real)
#
# Para usar a API real de uma transportadora, preencha o arquivo .env
# (veja o .env.example). A chave de acesso NUNCA fica no código.
# =============================================================================

# --- Ferramentas da biblioteca padrão (já vêm com o Python) ---

# argparse -> ler opções digitadas no terminal (como --api).
import argparse

# os -> ler "variáveis de ambiente": configurações guardadas FORA do código.
import os

# re -> expressões regulares: um "molde" para conferir o formato do código.
import re

# sys -> encerrar o programa com código de erro (sys.exit).
import sys

# time -> esperar alguns segundos entre uma tentativa e outra.
import time

# datetime, date -> datas e horas ("hoje", "data do último evento").
from datetime import date, datetime

# Path -> lidar com caminhos de pastas e arquivos em qualquer sistema.
from pathlib import Path

# --- Bibliotecas externas (instaladas pelo requirements.txt) ---

# pandas -> ler e escrever a planilha como uma TABELA.
import pandas as pd

# requests -> o "telefone" do Python: faz pedidos a endereços da internet (APIs).
import requests

# PatternFill, Font, Alignment -> pintar células, deixar texto em negrito etc.
from openpyxl.styles import Alignment, Font, PatternFill

# load_dotenv -> lê o arquivo .env. Se não estiver instalado, seguimos sem ele
# (a API simulada não precisa de configuração nenhuma).
try:
    from dotenv import load_dotenv
except ImportError:
    load_dotenv = None

# A nossa transportadora de mentira (arquivo api_simulada.py, nesta pasta).
import api_simulada


# -----------------------------------------------------------------------------
# CONFIGURAÇÕES
# -----------------------------------------------------------------------------
PASTA_PROJETO = Path(__file__).parent
ARQUIVO_PLANILHA = PASTA_PROJETO / "dados" / "encomendas.xlsx"

# Formato do código de rastreio: 2 letras + 9 números + 2 letras.
# ^ = começo, $ = fim, [A-Z]{2} = duas letras, \d{9} = nove números.
FORMATO_CODIGO = re.compile(r"^[A-Z]{2}\d{9}[A-Z]{2}$")

# Respostas HTTP que significam "problema passageiro do lado deles":
# vale a pena tentar de novo. (500 = erro interno, 502/504 = problema no
# caminho, 503 = serviço indisponível, 429 = "calma, muitos pedidos".)
STATUS_TENTAR_DE_NOVO = {429, 500, 502, 503, 504}

# Cores da planilha (código hexadecimal de cor, como no Excel).
CORES = {
    "ATRASADA":            "FFC7CE",  # vermelho claro
    "Entregue com atraso": "FCE4D6",  # laranja claro
    "Entregue no prazo":   "C6EFCE",  # verde claro
    "Erro na consulta":    "FFEB9C",  # amarelo
}

# Colunas que o robô escreve (as demais são do vendedor e não são tocadas).
COLUNAS_ROBO = [
    "status_atual", "local_atual", "ultima_movimentacao", "data_entrega",
    "situacao", "dias_atraso", "observacao", "consultado_em",
]


# =============================================================================
# ERROS "DO NEGÓCIO"
# =============================================================================
# Dois tipos de erro, como em qualquer central de atendimento:
#   - ErroRastreio: problema com UMA encomenda (código errado, não encontrado,
#     não respondeu). Anotamos na linha dela e seguimos para a próxima.
#   - ApiForaDoAr: a transportadora inteira não atende. Não adianta ligar
#     para as outras encomendas: paramos e avisamos.
class ErroRastreio(Exception):
    """Problema ao consultar UMA encomenda (a mensagem é para o usuário)."""


class ApiForaDoAr(Exception):
    """A API não responde de jeito nenhum: não adianta continuar."""


# =============================================================================
# ETAPA 1: CARREGAR AS CONFIGURAÇÕES
# =============================================================================
def carregar_configuracoes(api_digitada):
    """Junta as configurações do .env com o que foi digitado no terminal."""

    # Lê o .env (se existir) e coloca cada linha "NOME=valor" no ambiente.
    if load_dotenv is not None:
        load_dotenv(PASTA_PROJETO / ".env")

    # os.getenv("NOME", "padrão") -> pega a configuração; se não existir,
    # usa o valor padrão. Prioridade: o que foi digitado > .env > padrão.
    url = api_digitada or os.getenv("RASTREIO_API_URL", "").strip()

    try:
        timeout = float(os.getenv("RASTREIO_TIMEOUT", "3"))
        tentativas = int(os.getenv("RASTREIO_TENTATIVAS", "3"))
    except ValueError:
        raise ErroRastreio("RASTREIO_TIMEOUT e RASTREIO_TENTATIVAS no .env precisam ser números.")

    return {
        "url": url.rstrip("/"),                      # tira a "/" do final, se houver
        "token": os.getenv("RASTREIO_API_TOKEN", "").strip(),
        "timeout": timeout,                          # segundos esperando cada resposta
        "tentativas": max(1, tentativas),            # pelo menos 1 tentativa
    }


# =============================================================================
# ETAPA 2: LER A PLANILHA
# =============================================================================
def ler_planilha(caminho):
    """Abre a planilha de encomendas e confere se ela tem as colunas certas."""

    if not caminho.exists():
        raise ErroRastreio(
            f"Planilha não encontrada: {caminho}\n"
            "   Crie a planilha de exemplo com: python gerar_dados.py"
        )

    # sheet_name="Encomendas" -> lê só a aba das encomendas (não o Resumo).
    tabela = pd.read_excel(caminho, sheet_name="Encomendas")

    # Sem estas colunas o robô não sabe o que consultar nem comparar.
    obrigatorias = ["codigo_rastreio", "previsao_entrega"]
    faltando = [c for c in obrigatorias if c not in tabela.columns]
    if faltando:
        raise ErroRastreio(f"A planilha não tem a(s) coluna(s): {', '.join(faltando)}")

    return tabela


# =============================================================================
# ETAPA 3: CONSULTAR A API (com novas tentativas)
# =============================================================================
def consultar_api(codigo, config):
    """Pergunta à API onde está a encomenda. Devolve a resposta em JSON (dicionário)."""

    endereco = f"{config['url']}/v1/rastreio/{codigo}"

    # Cabeçalhos = "informações do envelope". Se houver chave de acesso
    # (token), ela vai aqui, e não no endereço, para não aparecer em logs.
    cabecalhos = {"Accept": "application/json"}
    if config["token"]:
        cabecalhos["Authorization"] = f"Bearer {config['token']}"

    espera = 1   # segundos antes da 2ª tentativa (depois dobra: 1, 2, 4...)
    problema = ""

    # range(1, 4) -> 1, 2, 3: o número de cada tentativa.
    for tentativa in range(1, config["tentativas"] + 1):
        try:
            # O pedido em si. timeout = "se não responder em X segundos, desligue".
            resposta = requests.get(endereco, headers=cabecalhos, timeout=config["timeout"])

        except requests.exceptions.Timeout:
            problema = f"a transportadora não respondeu em {config['timeout']:g} segundos"

        except requests.exceptions.ConnectionError:
            problema = "não foi possível conectar à API"
            # Na última tentativa sem conseguir nem conectar: a API está fora do ar.
            if tentativa == config["tentativas"]:
                raise ApiForaDoAr(
                    f"Não consegui conectar a {config['url']} depois de "
                    f"{config['tentativas']} tentativas."
                )

        else:
            # Chegou uma resposta. O "status_code" diz se deu certo.
            if resposta.status_code == 200:
                try:
                    return resposta.json()   # transforma o texto JSON em dicionário
                except ValueError:
                    raise ErroRastreio("a API respondeu algo que não é JSON")

            if resposta.status_code == 404:
                # Não adianta tentar de novo: o código não existe lá.
                raise ErroRastreio("código não encontrado na transportadora")

            if resposta.status_code == 400:
                raise ErroRastreio("a transportadora recusou o código (formato inválido)")

            if resposta.status_code in (401, 403):
                # Chave errada vale para TODAS as encomendas: paramos tudo.
                raise ApiForaDoAr(
                    "A API recusou o acesso (erro "
                    f"{resposta.status_code}). Confira RASTREIO_API_TOKEN no .env."
                )

            if resposta.status_code in STATUS_TENTAR_DE_NOVO:
                problema = f"a transportadora está instável (erro {resposta.status_code})"
            else:
                raise ErroRastreio(f"resposta inesperada da API (erro {resposta.status_code})")

        # Se chegou aqui, a tentativa falhou por um motivo passageiro.
        if tentativa < config["tentativas"]:
            if tentativa == 1:
                print()   # pula a linha do "🔎 código" para os avisos ficarem legíveis
            print(f"   ⏳ Tentativa {tentativa} de {config['tentativas']} falhou: "
                  f"{problema}. Tentando de novo em {espera}s...")
            time.sleep(espera)
            espera *= 2   # cada nova espera é o dobro da anterior

    raise ErroRastreio(f"{problema} ({config['tentativas']} tentativas)")


# =============================================================================
# ETAPA 4: ENTENDER A RESPOSTA
# =============================================================================
def interpretar_resposta(dados):
    """Traduz a resposta da API para o 'idioma' da nossa planilha.

    ⚠️ Cada transportadora responde num formato diferente. Para trocar pela
    API real, normalmente só ESTA função precisa ser adaptada.
    """
    eventos = dados.get("eventos") or []
    if not eventos:
        raise ErroRastreio("a transportadora ainda não tem movimentações deste código")

    # A API manda o evento mais recente primeiro (posição 0 da lista).
    ultimo = eventos[0]
    quando = datetime.fromisoformat(ultimo["data_hora"])
    entregue = bool(dados.get("entregue"))

    return {
        "status_atual": ultimo["descricao"],
        "local_atual": ultimo.get("local", ""),
        "ultima_movimentacao": quando,
        # Se foi entregue, a data da entrega é a do último evento.
        "data_entrega": quando.date() if entregue else None,
        "entregue": entregue,
    }


# =============================================================================
# ETAPA 5: DECIDIR A SITUAÇÃO (no prazo, atrasada, entregue...)
# =============================================================================
def calcular_situacao(info, previsao, hoje):
    """Compara a entrega (ou o dia de hoje) com a previsão. Devolve (situação, dias de atraso)."""

    if info["entregue"]:
        # (data A - data B).days -> quantos dias de diferença.
        atraso = (info["data_entrega"] - previsao).days
        if atraso > 0:
            return "Entregue com atraso", atraso
        return "Entregue no prazo", 0

    # Ainda não chegou: se hoje já passou da previsão, está atrasada.
    atraso = (hoje - previsao).days
    if atraso > 0:
        return "ATRASADA", atraso
    return "No prazo", 0


# =============================================================================
# ETAPA 6: RASTREAR TODAS AS ENCOMENDAS
# =============================================================================
def rastrear_todas(tabela, config):
    """Consulta cada encomenda e devolve uma lista com o resultado de cada linha."""

    hoje = date.today()
    agora = datetime.now().replace(microsecond=0)
    resultados = []

    # iterrows() percorre a tabela linha por linha: (número da linha, linha).
    for posicao, linha in tabela.iterrows():
        # Valores anteriores desta linha (se o robô já rodou antes). Em caso
        # de erro, MANTEMOS o que já estava lá, em vez de apagar.
        anterior = {col: linha.get(col) for col in COLUNAS_ROBO}

        # str() garante texto; strip() tira espaços; upper() deixa maiúsculo.
        codigo = str(linha["codigo_rastreio"]).strip().upper()
        print(f"🔎 {codigo:<15}", end=" ")   # end=" " -> não pula linha ainda

        try:
            # 1) Confere o formato ANTES de ligar (economiza tempo e chamadas).
            if not FORMATO_CODIGO.match(codigo):
                raise ErroRastreio(
                    "código inválido (o formato é 2 letras + 9 números + 2 letras)"
                )

            # 2) Liga para a transportadora e entende a resposta.
            info = interpretar_resposta(consultar_api(codigo, config))

            # 3) Compara com a previsão de entrega.
            previsao = pd.Timestamp(linha["previsao_entrega"]).date()
            situacao, atraso = calcular_situacao(info, previsao, hoje)

            resultados.append({
                "status_atual": info["status_atual"],
                "local_atual": info["local_atual"],
                "ultima_movimentacao": info["ultima_movimentacao"],
                "data_entrega": info["data_entrega"],
                "situacao": situacao,
                "dias_atraso": atraso,
                "observacao": "",
                "consultado_em": agora,
            })
            icone = {"ATRASADA": "🔴", "Entregue com atraso": "🟠"}.get(situacao, "🟢")
            extra = f" ({atraso} dia(s) de atraso)" if atraso else ""
            print(f"{icone} {situacao}{extra}: {info['status_atual']}")

        except ErroRastreio as erro:
            # Problema só com ESTA encomenda: anota e segue para a próxima.
            print(f"⚠️  Erro: {erro}")
            anterior.update({
                "situacao": "Erro na consulta",
                "observacao": str(erro),
                "consultado_em": agora,
            })
            resultados.append(anterior)

        except ApiForaDoAr:
            # A transportadora inteira não atende: não adianta seguir.
            # "raise" sozinho repassa o mesmo erro para quem chamou (o main),
            # que avisa o usuário SEM salvar nada na planilha.
            print("❌")
            raise

    return resultados


# =============================================================================
# ETAPA 7: SALVAR A PLANILHA COM CORES
# =============================================================================
def salvar_planilha(tabela, resultados, caminho):
    """Escreve as colunas do robô na planilha, pinta as linhas e cria a aba Resumo."""

    # Transforma a lista de resultados numa tabela e "cola" ao lado das
    # colunas do vendedor (que ficam intactas).
    novas = pd.DataFrame(resultados, columns=COLUNAS_ROBO)
    originais = tabela.drop(columns=[c for c in COLUNAS_ROBO if c in tabela.columns])
    final = pd.concat([originais.reset_index(drop=True), novas], axis=1)

    # Aba Resumo: quantas encomendas em cada situação.
    resumo = (
        final["situacao"].fillna("Não consultada")
        .value_counts()                      # conta quantas vezes cada texto aparece
        .rename_axis("situacao")
        .reset_index(name="quantidade")
    )

    try:
        # ExcelWriter = abrir o arquivo uma vez e escrever várias abas nele.
        with pd.ExcelWriter(caminho, engine="openpyxl") as escritor:
            final.to_excel(escritor, sheet_name="Encomendas", index=False)
            resumo.to_excel(escritor, sheet_name="Resumo", index=False)
            formatar(escritor.book["Encomendas"], final)
            formatar(escritor.book["Resumo"], resumo)
    except PermissionError:
        # Clássico do Windows: a planilha está aberta no Excel.
        raise ErroRastreio(
            f"Não consegui salvar {caminho.name}: feche a planilha no Excel e rode de novo."
        )
    return final


def formatar(aba, tabela):
    """Deixa a aba bonita: cabeçalho, larguras, formato de data e cores por situação."""

    # Cabeçalho (linha 1) em negrito, com fundo cinza.
    for celula in aba[1]:
        celula.font = Font(bold=True)
        celula.fill = PatternFill("solid", fgColor="D9D9D9")
        celula.alignment = Alignment(horizontal="center")

    # Para cada coluna: largura e formato de data.
    for numero, nome in enumerate(tabela.columns, start=1):
        letra = aba.cell(row=1, column=numero).column_letter   # 1 -> "A", 2 -> "B"...
        # Largura = o maior texto da coluna (pd.notna pula as células vazias).
        maior = max([len(str(nome))] + [len(str(v)) for v in tabela[nome] if pd.notna(v)])
        aba.column_dimensions[letra].width = min(maior + 2, 50)

        if nome in ("data_envio", "previsao_entrega", "data_entrega"):
            formato = "DD/MM/YYYY"
        elif nome in ("ultima_movimentacao", "consultado_em"):
            formato = "DD/MM/YYYY HH:MM"
        else:
            continue
        for linha in range(2, aba.max_row + 1):
            aba.cell(row=linha, column=numero).number_format = formato

    # Pinta a LINHA INTEIRA conforme a situação (só na aba Encomendas).
    if "situacao" in tabela.columns:
        for i, situacao in enumerate(tabela["situacao"], start=2):   # dados começam na linha 2
            cor = CORES.get(situacao)
            if cor is None:
                continue
            for celula in aba[i]:
                celula.fill = PatternFill("solid", fgColor=cor)
            if situacao == "ATRASADA":
                for celula in aba[i]:
                    celula.font = Font(bold=True, color="9C0006")   # vermelho escuro

    # Congela o cabeçalho: ao rolar a planilha, ele continua visível.
    aba.freeze_panes = "A2"


# =============================================================================
# ETAPA 8: MOSTRAR O RESUMO NO TERMINAL
# =============================================================================
def mostrar_resumo(final, caminho):
    contagem = final["situacao"].value_counts()
    print("\n" + "=" * 60)
    print("📦 RESUMO DO RASTREIO")
    print("=" * 60)
    for situacao, quantidade in contagem.items():
        print(f"   {situacao:<22} {quantidade:>3}")

    atrasadas = final[final["situacao"] == "ATRASADA"]
    if not atrasadas.empty:
        print("\n🔴 ATRASADAS (cobrar a transportadora / avisar o cliente):")
        for _, linha in atrasadas.iterrows():
            print(f"   {linha['codigo_rastreio']}  {linha['cliente']:<28} "
                  f"{int(linha['dias_atraso'])} dia(s) | {linha['status_atual']}")

    print(f"\n✅ Planilha atualizada: {caminho.relative_to(PASTA_PROJETO) if caminho.is_relative_to(PASTA_PROJETO) else caminho}")


# =============================================================================
# PROGRAMA PRINCIPAL
# =============================================================================
def ler_comando():
    """Define as opções aceitas no terminal."""
    leitor = argparse.ArgumentParser(
        description="Consulta o rastreio das encomendas e atualiza a planilha."
    )
    leitor.add_argument("--api", help="endereço de outra API (padrão: .env ou API simulada)")
    leitor.add_argument("--planilha", type=Path, default=ARQUIVO_PLANILHA,
                        help="planilha de encomendas (padrão: dados/encomendas.xlsx)")
    return leitor.parse_args()


def main():
    opcoes = ler_comando()
    servidor_simulado = None

    try:
        config = carregar_configuracoes(opcoes.api)
        tabela = ler_planilha(opcoes.planilha)

        # Sem API configurada -> liga a transportadora de mentira.
        if not config["url"]:
            try:
                servidor_simulado = api_simulada.iniciar_em_segundo_plano()
            except OSError:
                raise ErroRastreio(
                    f"A porta {api_simulada.PORTA_PADRAO} já está em uso. Se a "
                    "api_simulada.py estiver aberta em outro terminal, rode:\n"
                    f"   python rastrear_encomendas.py --api http://localhost:{api_simulada.PORTA_PADRAO}"
                )
            config["url"] = f"http://127.0.0.1:{api_simulada.PORTA_PADRAO}"
            print("🧪 Usando a API SIMULADA (dados fictícios). Para a API real, veja o .env.example.\n")
        else:
            print(f"🌐 Usando a API: {config['url']}\n")

        print(f"Consultando {len(tabela)} encomendas...\n")

        try:
            resultados = rastrear_todas(tabela, config)
        except ApiForaDoAr as erro:
            print(f"\n❌ A API está fora do ar ou recusou o acesso.\n   {erro}")
            print("   Nada foi alterado na planilha. Confira o endereço/chave no .env\n"
                  "   ou tente mais tarde. (Com RASTREIO_API_URL vazio, o robô usa a API simulada.)")
            sys.exit(1)

        final = salvar_planilha(tabela, resultados, opcoes.planilha)
        mostrar_resumo(final, opcoes.planilha)

    except ErroRastreio as erro:
        print(f"❌ {erro}")
        sys.exit(1)
    finally:
        # finally -> roda SEMPRE, com ou sem erro: desliga a API simulada.
        if servidor_simulado is not None:
            servidor_simulado.shutdown()


# Só roda o main() se este arquivo for executado diretamente.
if __name__ == "__main__":
    main()
