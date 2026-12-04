# 🗂️ Organizador Automático de Arquivos

Automação em Python que arruma uma pasta bagunçada: dá um **nome padronizado** a cada arquivo (`2026-11-06_nota_fiscal_1024_beta.pdf`) e o move para uma subpasta, separando por **tipo**, por **mês** ou por **cliente**. Roda primeiro em **modo teste**, nunca apaga nada, nunca sobrescreve um arquivo e deixa um **log** de tudo o que fez.

> Projeto 4 de 10 do meu portfólio de automações administrativas e logísticas.
> Todos os dados são **fictícios**: os arquivos de exemplo são gerados por script e os clientes (Alfa, Beta, Gama, Delta) foram inventados.

---

## 🧩 O problema

A pasta de Downloads (ou a pasta compartilhada do setor) vira um depósito: contratos, boletos, notas fiscais, fotos de entrega, planilhas e orçamentos, todos misturados e com nomes do tipo `Orçamento Gama FINAL.pdf`, `orcamento_gama_v2.pdf` e `nota fiscal 1024 BETA.PDF`.

Encontrar um documento leva minutos, ninguém sabe qual é a versão mais nova, e arrumar à mão (renomear um por um e arrastar para a pasta certa) toma **cerca de 1 hora por semana** e sempre fica pela metade.

## ⏱️ Antes e depois

| | Antes (manual) | Depois (com o script) |
|---|---|---|
| Tempo para arrumar 100 arquivos | ~1 hora | segundos |
| Padrão de nomes | Cada um escreve de um jeito | `AAAA-MM-DD_nome_sem_acento.ext` para todos |
| Arquivos com o mesmo nome | Um substitui o outro sem aviso | O novo ganha `_2`, nada é perdido |
| Separar por cliente ou por mês | Trabalho repetido para cada critério | Basta trocar `--modo` |
| Saber o que foi movido | Ninguém lembra | Log em CSV com origem e destino de cada arquivo |

**A pasta antes:**

```
bagunca/
├── Captura de tela 2026-11-03.png
├── Contrato Cliente Alfa.docx
├── NF 1023 - Beta Logística.pdf
├── nota fiscal 1024 BETA.PDF
├── Orçamento Gama FINAL.pdf
├── Relatório Mensal.xlsx
├── relatorio mensal.xlsx
├── foto entrega caminhão.JPG
├── ... (22 arquivos soltos)
└── Pasta antiga/            ← subpasta: não é tocada
```

**A pasta depois** (`--modo tipo`):

```
bagunca/
├── Apresentacoes/
│   └── 2026-10-21_proposta_comercial_delta.pptx
├── Compactados/
│   └── 2026-11-30_backup_documentos.zip
├── Documentos/
│   ├── 2026-09-02_contrato_cliente_alfa.docx
│   ├── 2026-10-07_nf_1023_beta_logistica.pdf
│   ├── 2026-11-06_nota_fiscal_1024_beta.pdf
│   └── ... (9 arquivos)
├── Imagens/
│   ├── 2026-11-03_captura_de_tela_2026_11_03.png
│   ├── 2026-11-17_foto_entrega_caminhao.jpg
│   └── ... (5 arquivos)
├── Outros/
│   └── 2026-10-30_arquivo_sem_extensao
├── Planilhas/
│   ├── 2026-11-28_relatorio_mensal.xlsx
│   ├── 2026-11-28_relatorio_mensal_2.xlsx   ← nome repetido, nada sobrescrito
│   └── ... (5 arquivos)
└── Pasta antiga/
```

## ⚙️ Como funciona

Para cada arquivo **solto** da pasta, o script:

1. **lê a data** da última modificação do arquivo;
2. **limpa o nome**: tira acentos, deixa minúsculo e troca espaços e símbolos por `_`, colocando a data na frente;
3. **escolhe a subpasta** conforme o modo:

   | Modo | Exemplo de subpasta | Regra |
   |---|---|---|
   | `tipo` (padrão) | `Documentos/`, `Imagens/`, `Planilhas/` | pela extensão do arquivo |
   | `data` | `2026-09/`, `2026-10/`, `2026-11/` | pelo mês da data do arquivo |
   | `cliente` | `Cliente Alfa/`, `Beta Logistica/`, `Sem cliente/` | por palavra-chave no nome |

4. **confere se o nome está livre**; se não estiver, acrescenta `_2`, `_3`...;
5. **move** o arquivo (só com `--executar`) e anota tudo no log.

### 🔒 Segurança

- **Modo teste por padrão**: sem `--executar`, nada sai do lugar, o script só mostra o plano.
- **Nunca apaga** arquivos e **nunca sobrescreve**: nomes repetidos ganham `_2`.
- Só mexe nos arquivos **soltos dentro da pasta indicada**: ignora subpastas, arquivos ocultos e atalhos (links), e confere que todo destino fica dentro da pasta.
- **Recusa pastas perigosas**: a raiz do disco, a sua pasta pessoal e a própria pasta do projeto.
- Se um arquivo dá erro (por exemplo, está aberto em outro programa), ele é anotado e o script segue com os outros.

### Resultado no terminal (modo teste)

![Saída do script no terminal](imagens/terminal.png)

## 📁 Estrutura

```
04-organizador-arquivos/
├── organizar_arquivos.py   # script principal (renomeia e separa os arquivos)
├── gerar_dados.py          # cria a pasta bagunca/ com 22 arquivos fictícios
├── bagunca/                # a pasta de exemplo (criada ao rodar, fora do Git)
├── logs/                   # logs em CSV de cada execução (fora do Git)
├── imagens/                # prints usados neste README
├── requirements.txt
└── CHECKLIST.md
```

## ▶️ Como rodar

Pré-requisito: **Python 3.10 ou mais novo**. Não precisa instalar nenhuma biblioteca: tudo vem com o Python.

```bash
# 1. Entre na pasta do projeto
cd 04-organizador-arquivos

# 2. Crie a pasta bagunçada de exemplo
python gerar_dados.py

# 3. Veja o que seria feito (modo teste, não mexe em nada)
python organizar_arquivos.py

# 4. Arrume de verdade
python organizar_arquivos.py --executar
```

Outras opções:

```bash
python organizar_arquivos.py --modo data       # separa por mês
python organizar_arquivos.py --modo cliente    # separa por cliente
python organizar_arquivos.py --pasta "C:\Users\voce\Downloads"   # outra pasta
python organizar_arquivos.py --help            # mostra todas as opções
```

Para testar de novo do zero, rode `python gerar_dados.py` outra vez. Para usar com os seus clientes, edite o dicionário `CLIENTES` no começo do `organizar_arquivos.py`; para novas extensões, edite `CATEGORIAS`.

O log de cada execução fica em `logs/` (abre no Excel), com as colunas `arquivo_original`, `novo_caminho` e `situacao`.

## 🛠️ Tecnologias

Só a **biblioteca padrão do Python 3**:

- **pathlib**: caminhos de pastas e arquivos em qualquer sistema
- **shutil**: mover arquivos
- **os**: checar que o destino fica dentro da pasta (e, no gerador, "carimbar" a data dos arquivos)
- **argparse**: opções de linha de comando (`--modo`, `--pasta`, `--executar`)
- **re** + **unicodedata**: limpar os nomes (tirar acentos e símbolos)
- **csv**: gravar o log

## 💡 O que aprendi

- Percorrer os arquivos de uma pasta e ler a extensão e a data de cada um
- Padronizar textos (sem acento, minúsculo, sem símbolos) com `unicodedata` e expressões regulares
- Criar um "modo teste" (*dry-run*) antes de qualquer ação que muda arquivos
- Evitar sobrescrever arquivos com nomes repetidos
- Pensar em segurança: limitar a automação a uma pasta e recusar pastas perigosas
- Receber opções pelo terminal com `argparse`

## 🚀 Próximos passos

- Opção `--desfazer`, que lê o log e devolve cada arquivo ao lugar original
- Rodar sozinho todo dia (Agendador de Tarefas do Windows ou `cron`)
- Detectar arquivos duplicados pelo conteúdo, não só pelo nome
- Juntar com o [Projeto 3](../03-extracao-dados-pdf/) para ler o cliente de dentro das notas fiscais em PDF
