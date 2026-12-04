# =============================================================================
# api_simulada.py
# -----------------------------------------------------------------------------
# O QUE ESTE ARQUIVO FAZ?
# Finge ser a API de uma TRANSPORTADORA, rodando no seu próprio computador.
#
# POR QUE SIMULAR?
# As APIs de rastreio de verdade (Correios, Jadlog, Loggi, Total Express...)
# exigem cadastro, contrato e uma chave de acesso. Para o projeto rodar em
# qualquer computador, SEM conta nenhuma, criamos uma "transportadora de
# mentira" que responde do mesmo jeito que uma de verdade responderia.
#
# ANALOGIA: é um simulador de voo. O piloto (nosso robô) treina todos os
# comandos de verdade; só o avião é de mentira. Quando trocar pelo avião real
# (a API real), os comandos são os mesmos.
#
# O QUE É UMA API?
# É um "balcão de atendimento" para PROGRAMAS (e não para pessoas). O programa
# faz um pedido num endereço da internet, e a API devolve a resposta em JSON
# (um texto organizado em "campo": valor). Exemplo de pedido:
#   GET http://localhost:8765/v1/rastreio/TX100000017BR
#
# AS RESPOSTAS POSSÍVEIS (cada uma tem um "código HTTP", o número da senha):
#   200 OK           -> achou: devolve os eventos da encomenda
#   400 Bad Request  -> o código está num formato inválido
#   404 Not Found    -> o código não existe na transportadora
#   503 Unavailable  -> a transportadora está instável (tente de novo)
#   (sem resposta)   -> demora demais: o robô desiste (timeout)
#
# COMO RODAR SOZINHA (opcional, para ver as respostas no navegador):
#   python api_simulada.py
#   e abra: http://localhost:8765/v1/rastreio/TX100000017BR
#
# Você NÃO precisa rodar este arquivo antes do robô: o rastrear_encomendas.py
# liga a API simulada sozinho quando nenhuma API real está configurada.
# =============================================================================

# json -> ler o "banco" da transportadora e montar as respostas.
import json

# re -> expressões regulares, para conferir o FORMATO do código.
import re

# threading -> rodar a API "em segundo plano", ao mesmo tempo que o robô.
import threading

# time -> fazer a API "demorar" de propósito (para simular lentidão).
import time

# http.server -> um servidor web simples que já vem com o Python.
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

# Path -> lidar com caminhos de pastas e arquivos.
from pathlib import Path


PASTA_PROJETO = Path(__file__).parent
ARQUIVO_DADOS = PASTA_PROJETO / "dados" / "api_simulada.json"
PORTA_PADRAO = 8765

# Quanto tempo a resposta "lenta" demora (bem mais que o robô aceita esperar).
SEGUNDOS_LENTO = 10

# Formato do código: 2 letras + 9 números + 2 letras (ex.: TX100000017BR).
FORMATO_CODIGO = re.compile(r"^[A-Z]{2}\d{9}[A-Z]{2}$")

# Guarda quantas vezes cada código "instável" já foi consultado.
# O Lock é um "cadeado": evita que dois pedidos mexam no contador ao mesmo tempo.
_tentativas = {}
_cadeado = threading.Lock()


class AtendenteTransportadora(BaseHTTPRequestHandler):
    """O 'atendente do balcão': recebe cada pedido e devolve a resposta."""

    # Se True, mostra no terminal cada pedido recebido.
    mostrar_log = False

    def responder(self, status, conteudo):
        """Envia a resposta em JSON com o código HTTP informado."""
        corpo = json.dumps(conteudo, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(corpo)))
        self.end_headers()
        try:
            self.wfile.write(corpo)
        except (BrokenPipeError, ConnectionResetError):
            pass  # o robô já desistiu de esperar (timeout); tudo bem

    def do_GET(self):
        """Chamado a cada pedido do tipo GET ("me mostre...")."""

        # Só atendemos endereços do tipo /v1/rastreio/<codigo>
        prefixo = "/v1/rastreio/"
        if not self.path.startswith(prefixo):
            self.responder(404, {"erro": "Endereço não existe. Use /v1/rastreio/<codigo>"})
            return

        codigo = self.path[len(prefixo):].strip().upper()

        if not FORMATO_CODIGO.match(codigo):
            self.responder(400, {"erro": f"Código em formato inválido: {codigo}"})
            return

        # Lê o arquivo a cada pedido: se você rodar gerar_dados.py de novo,
        # a API já usa os dados novos.
        banco = json.loads(ARQUIVO_DADOS.read_text(encoding="utf-8"))
        encomenda = banco.get(codigo)

        if encomenda is None:
            self.responder(404, {"erro": f"Código {codigo} não encontrado"})
            return

        # --- Comportamentos "de propósito" para testar o robô ---
        if encomenda.get("simular") == "lento":
            time.sleep(SEGUNDOS_LENTO)   # o robô vai desistir antes disso

        if encomenda.get("simular") == "instavel":
            with _cadeado:
                _tentativas[codigo] = _tentativas.get(codigo, 0) + 1
                vez = _tentativas[codigo]
            if vez % 2 == 1:   # 1ª, 3ª, 5ª... vez: falha. 2ª, 4ª...: funciona.
                self.responder(503, {"erro": "Serviço temporariamente indisponível"})
                return

        self.responder(200, {
            "codigo": codigo,
            "transportadora": encomenda["transportadora"],
            "entregue": encomenda["entregue"],
            "eventos": encomenda["eventos"],
        })

    def log_message(self, formato, *args):
        """Controla o 'diário' do servidor (só mostra se mostrar_log=True)."""
        if self.mostrar_log:
            super().log_message(formato, *args)


def iniciar_em_segundo_plano(porta=PORTA_PADRAO):
    """Liga a API simulada numa 'thread' (um ajudante que trabalha em paralelo).

    Devolve o servidor, para o robô poder desligá-lo no final.
    """
    servidor = ThreadingHTTPServer(("127.0.0.1", porta), AtendenteTransportadora)
    servidor.daemon_threads = True   # ajudantes não seguram o programa aberto
    thread = threading.Thread(target=servidor.serve_forever, daemon=True)
    thread.start()
    return servidor


if __name__ == "__main__":
    if not ARQUIVO_DADOS.exists():
        print("❌ Dados não encontrados. Rode antes: python gerar_dados.py")
        raise SystemExit(1)
    AtendenteTransportadora.mostrar_log = True
    servidor = ThreadingHTTPServer(("127.0.0.1", PORTA_PADRAO), AtendenteTransportadora)
    print(f"🚚 API simulada no ar: http://localhost:{PORTA_PADRAO}/v1/rastreio/TX100000017BR")
    print("   (Ctrl+C para desligar)")
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        print("\nAPI simulada desligada.")
