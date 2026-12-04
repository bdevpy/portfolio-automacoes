# =============================================================================
# gerar_dados.py
# -----------------------------------------------------------------------------
# O QUE ESTE ARQUIVO FAZ?
# Cria a planilha dados/clientes.csv com os pedidos de documento que o
# gerar_documentos.py vai transformar em contratos, recibos e declarações.
#
# TODOS OS DADOS SÃO FICTÍCIOS: empresas, CNPJs, endereços e pessoas foram
# inventados. Os CNPJs têm o formato certo (00.000.000/0000-00), mas não
# pertencem a ninguém.
#
# ANALOGIA: é a "pilha de pedidos" que chega na mesa do setor administrativo.
# Cada linha é um pedido: "faça um CONTRATO para a Alfa", "um RECIBO para a
# Beta"... Três pedidos vêm com problema DE PROPÓSITO, para mostrar que o
# programa sabe lidar com eles sem travar:
#   - o pedido 4 está sem CNPJ (campo faltando);
#   - o pedido 8 pede uma "procuração", mas não existe modelo para ela;
#   - o pedido 11 tem o valor escrito por extenso ("mil reais"), que não é número.
#
# COMO RODAR:
#   python gerar_dados.py
# =============================================================================

# csv -> lê e escreve arquivos .csv (uma "planilha em texto puro").
import csv

# Path -> lida com caminhos de pastas e arquivos em qualquer sistema.
from pathlib import Path

# Pasta onde este arquivo está, e a subpasta dados/ dentro dela.
PASTA_PROJETO = Path(__file__).parent
PASTA_DADOS = PASTA_PROJETO / "dados"
ARQUIVO_CSV = PASTA_DADOS / "clientes.csv"

# Os nomes das colunas (a primeira linha da planilha).
COLUNAS = [
    "numero", "tipo", "cliente", "cnpj", "endereco", "cidade",
    "responsavel", "servico", "valor", "data_inicio", "meses",
]

# Cada lista abaixo é UMA linha da planilha, na mesma ordem das COLUNAS.
# Repare: o valor usa PONTO como separador decimal (1850.00), que é o jeito
# que o computador entende. O script converte para "R$ 1.850,00" na hora de
# escrever o documento.
PEDIDOS = [
    ["1", "contrato", "Alfa Comércio de Alimentos Ltda.", "12.345.678/0001-90",
     "Rua das Palmeiras, 120", "São Paulo/SP", "Mariana Costa",
     "manutenção mensal de computadores e rede", "1850.00", "01/12/2026", "12"],
    ["2", "recibo", "Beta Logística e Transportes S.A.", "23.456.789/0001-01",
     "Av. Industrial, 4500", "Guarulhos/SP", "Carlos Menezes",
     "consultoria em roteirização de entregas (novembro/2026)", "3200.00", "01/11/2026", ""],
    ["3", "declaracao", "Gama Materiais de Construção Eireli", "34.567.890/0001-12",
     "Rua do Comércio, 88", "Campinas/SP", "Ana Ribeiro",
     "suporte técnico e backup de dados", "980.50", "15/03/2025", ""],
    # Pedido 4: CNPJ VAZIO de propósito -> deve virar "campo faltando".
    ["4", "contrato", "Delta Distribuidora de Bebidas Ltda.", "",
     "Rod. dos Bandeirantes, km 25", "Jundiaí/SP", "Roberto Lima",
     "controle de estoque terceirizado", "4100.00", "01/01/2027", "24"],
    ["5", "recibo", "Épsilon Papelaria e Escritório ME", "45.678.901/0001-23",
     "Rua XV de Novembro, 310", "Santos/SP", "Juliana Prado",
     "instalação de impressoras em rede", "650.00", "10/11/2026", ""],
    ["6", "contrato", "Zeta Clínica Veterinária Ltda.", "56.789.012/0001-34",
     "Av. Brasil, 1500", "Sorocaba/SP", "Fernanda Alves",
     "gestão do sistema de agendamento", "1290.00", "01/12/2026", "6"],
    ["7", "declaracao", "Eta Transportadora Expressa Ltda.", "67.890.123/0001-45",
     "Rua dos Andradas, 77", "Ribeirão Preto/SP", "Paulo Nogueira",
     "monitoramento de frota", "2750.00", "05/08/2024", ""],
    # Pedido 8: tipo "procuracao" NÃO tem modelo -> deve virar "modelo ausente".
    ["8", "procuracao", "Teta Engenharia e Projetos S.A.", "78.901.234/0001-56",
     "Av. Paulista, 900", "São Paulo/SP", "Lucas Martins",
     "representação junto a órgãos públicos", "0", "01/12/2026", ""],
    ["9", "recibo", "Iota Farmácia Popular Ltda.", "89.012.345/0001-67",
     "Rua Sete de Setembro, 45", "Bauru/SP", "Camila Duarte",
     "treinamento de equipe em planilhas (16 horas)", "1440.00", "20/11/2026", ""],
    ["10", "contrato", "Kapa Armazéns Gerais Ltda.", "90.123.456/0001-78",
     "Estrada Velha, 2000", "Osasco/SP", "Ricardo Souza",
     "automação de relatórios de estoque", "2300.00", "15/12/2026", "12"],
    # Pedido 11: valor por extenso -> deve virar "valor inválido".
    ["11", "recibo", "Lambda Autopeças Ltda.", "01.234.567/0001-89",
     "Av. dos Autonomistas, 600", "Barueri/SP", "Sérgio Tavares",
     "configuração de sistema de vendas", "mil reais", "25/11/2026", ""],
    ["12", "declaracao", "Mi Serviços de Limpeza Ltda.", "11.222.333/0001-44",
     "Rua Floriano Peixoto, 15", "São José dos Campos/SP", "Beatriz Rocha",
     "manutenção de computadores", "720.00", "02/02/2026", ""],
]


def main():
    # Cria a pasta dados/ (se já existir, tudo bem: exist_ok=True).
    PASTA_DADOS.mkdir(exist_ok=True)

    # Abre o arquivo para ESCREVER ("w").
    # encoding="utf-8-sig" -> mantém os acentos e faz o Excel abrir certinho.
    # newline=""           -> evita linhas em branco extras no Windows.
    with open(ARQUIVO_CSV, "w", encoding="utf-8-sig", newline="") as arquivo:
        # delimiter=";" -> o Excel em português usa ponto e vírgula.
        escritor = csv.writer(arquivo, delimiter=";")
        escritor.writerow(COLUNAS)      # primeira linha: os títulos
        escritor.writerows(PEDIDOS)     # demais linhas: os pedidos

    print(f"Planilha criada: {ARQUIVO_CSV.relative_to(PASTA_PROJETO)}")
    print(f"{len(PEDIDOS)} pedidos de documento (3 com problema de propósito).")


# Só roda o main() se este arquivo for executado diretamente
# (e não quando ele é "importado" por outro arquivo).
if __name__ == "__main__":
    main()
