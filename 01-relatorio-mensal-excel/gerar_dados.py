# =============================================================================
# gerar_dados.py
# -----------------------------------------------------------------------------
# O QUE ESTE ARQUIVO FAZ?
# Cria uma planilha (arquivo CSV) com vendas e despesas FICTÍCIAS de um mês.
# Fictício = inventado. Nunca usamos dados reais de empresas em portfólio!
#
# ANALOGIA: pense neste script como um "ator" que finge ser o caixa de uma loja
# durante um mês inteiro, anotando tudo que entrou e saiu num caderno.
# =============================================================================

# "import" = trazer uma caixa de ferramentas pronta para dentro do nosso código.
# random -> ferramenta para sortear números (como jogar dados).
import random

# csv -> ferramenta para escrever arquivos CSV.
# CSV = "valores separados por vírgula": uma planilha em formato de texto simples.
import csv

# date e timedelta -> ferramentas para trabalhar com datas.
# date = uma data (ex.: 01/11/2026). timedelta = uma "distância" entre datas (ex.: 1 dia).
from datetime import date, timedelta

# Path -> ferramenta para lidar com caminhos de pastas e arquivos sem dor de cabeça.
from pathlib import Path


# -----------------------------------------------------------------------------
# CONFIGURAÇÕES (valores que você pode mudar facilmente)
# Escrevemos em MAIÚSCULAS para avisar: "isto é uma configuração fixa".
# -----------------------------------------------------------------------------

# A "semente" faz o sorteio ser sempre igual toda vez que rodamos.
# É como embaralhar o baralho sempre do mesmo jeito: bom para testar.
SEMENTE = 42

# Ano e mês dos dados que vamos inventar.
ANO = 2026
MES = 11

# Onde o arquivo será salvo. Path(__file__).parent = "a pasta onde este script está".
PASTA_DADOS = Path(__file__).parent / "dados"
ARQUIVO_SAIDA = PASTA_DADOS / f"transacoes_{ANO}_{MES:02d}.csv"

# Dicionário = uma "agenda" que liga uma chave a um valor.
# Aqui: cada categoria de VENDA aponta para a faixa de preço (mínimo, máximo).
CATEGORIAS_VENDA = {
    "Eletrônicos": (150, 2500),
    "Papelaria": (10, 200),
    "Móveis": (300, 3000),
    "Serviços": (100, 1200),
}

# O mesmo para as DESPESAS (o dinheiro que sai).
CATEGORIAS_DESPESA = {
    "Aluguel": (4000, 4000),       # aluguel é fixo: mínimo = máximo
    "Salários": (18000, 22000),    # folha de pagamento da equipe
    "Fornecedores": (8000, 14000), # compra de mercadoria para revender
    "Energia": (600, 900),
    "Transporte": (50, 400),
    "Marketing": (200, 1500),
}


def gerar_transacoes():
    """Cria e devolve uma LISTA de transações inventadas para o mês."""

    # Fixamos a semente para que os números sorteados sejam sempre os mesmos.
    random.seed(SEMENTE)

    # Lista vazia = uma "caixa" onde vamos guardar cada transação.
    transacoes = []

    # Primeiro dia do mês (ex.: 2026-11-01).
    dia = date(ANO, MES, 1)

    # "while" = "enquanto". Repete o bloco ENQUANTO ainda estivermos no mesmo mês.
    while dia.month == MES:

        # Em cada dia, sorteamos entre 2 e 6 vendas.
        quantidade_vendas = random.randint(2, 6)

        # "for" = "para cada". Repete o bloco 'quantidade_vendas' vezes.
        for _ in range(quantidade_vendas):
            # Sorteia uma categoria da lista de categorias de venda.
            categoria = random.choice(list(CATEGORIAS_VENDA))
            # Pega a faixa de preço daquela categoria.
            minimo, maximo = CATEGORIAS_VENDA[categoria]
            # Sorteia um valor dentro da faixa e arredonda para 2 casas (centavos).
            valor = round(random.uniform(minimo, maximo), 2)
            # Guarda a transação como um dicionário (uma "ficha" com campos).
            transacoes.append({
                "data": dia.isoformat(),          # data no formato 2026-11-01
                "tipo": "Venda",
                "categoria": categoria,
                "descricao": f"Venda de {categoria.lower()}",
                "valor": valor,
            })

        # Despesas: algumas acontecem em dias específicos do mês.
        if dia.day == 5:  # dia 5: paga aluguel e salários
            for categoria in ["Aluguel", "Salários"]:
                minimo, maximo = CATEGORIAS_DESPESA[categoria]
                transacoes.append({
                    "data": dia.isoformat(),
                    "tipo": "Despesa",
                    "categoria": categoria,
                    "descricao": f"Pagamento de {categoria.lower()}",
                    "valor": round(random.uniform(minimo, maximo), 2),
                })

        if dia.day in (1, 8, 15, 22):  # toda semana: compra de mercadoria
            minimo, maximo = CATEGORIAS_DESPESA["Fornecedores"]
            transacoes.append({
                "data": dia.isoformat(),
                "tipo": "Despesa",
                "categoria": "Fornecedores",
                "descricao": "Compra de mercadoria",
                "valor": round(random.uniform(minimo, maximo), 2),
            })

        if dia.day == 10:  # dia 10: conta de energia
            minimo, maximo = CATEGORIAS_DESPESA["Energia"]
            transacoes.append({
                "data": dia.isoformat(),
                "tipo": "Despesa",
                "categoria": "Energia",
                "descricao": "Conta de energia",
                "valor": round(random.uniform(minimo, maximo), 2),
            })

        # Transporte e marketing aparecem de vez em quando (30% de chance por dia).
        if random.random() < 0.3:
            categoria = random.choice(["Transporte", "Marketing"])
            minimo, maximo = CATEGORIAS_DESPESA[categoria]
            transacoes.append({
                "data": dia.isoformat(),
                "tipo": "Despesa",
                "categoria": categoria,
                "descricao": f"Gasto com {categoria.lower()}",
                "valor": round(random.uniform(minimo, maximo), 2),
            })

        # Avança para o dia seguinte. Sem isso, o "while" nunca terminaria!
        dia = dia + timedelta(days=1)

    # Devolve a lista completa para quem chamou a função.
    return transacoes


def salvar_csv(transacoes, caminho):
    """Salva a lista de transações num arquivo CSV."""

    # Cria a pasta "dados" se ela ainda não existir.
    caminho.parent.mkdir(parents=True, exist_ok=True)

    # "with open(...)" abre o arquivo e FECHA sozinho no final (como uma porta com mola).
    # "w" = write (escrever). encoding="utf-8" = aceitar acentos (ç, ã, é...).
    with open(caminho, "w", newline="", encoding="utf-8") as arquivo:
        # DictWriter escreve dicionários como linhas da planilha.
        escritor = csv.DictWriter(arquivo, fieldnames=["data", "tipo", "categoria", "descricao", "valor"])
        escritor.writeheader()          # escreve a linha de títulos (cabeçalho)
        escritor.writerows(transacoes)  # escreve todas as transações


# Este "if" significa: "só rode o código abaixo se EU executar este arquivo diretamente".
# Se outro arquivo importar este, o código abaixo NÃO roda sozinho.
if __name__ == "__main__":
    lista = gerar_transacoes()
    salvar_csv(lista, ARQUIVO_SAIDA)
    # len(lista) = quantos itens tem na lista.
    print(f"✅ {len(lista)} transações fictícias salvas em: {ARQUIVO_SAIDA}")
