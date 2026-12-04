# 🤖 Portfólio de Automações em Python

Coleção de **10 automações em Python** para tarefas reais de **administração** e **logística**: relatórios, e-mails, PDFs, arquivos, documentos, estoque, entregas, fretes e notas fiscais.

Cada projeto fica em sua própria pasta, com código comentado, README explicando o problema que resolve, instruções para rodar e **dados 100% fictícios**.

## 📋 Projetos

| # | Projeto | Área | Status |
|---|---|---|---|
| 1 | [Relatório mensal em Excel](01-relatorio-mensal-excel/) | Administrativo | ✅ Concluído |
| 2 | [Envio de e-mails em massa](02-envio-emails-massa/) | Administrativo | ✅ Concluído |
| 3 | [Extração de dados de PDFs](03-extracao-dados-pdf/) | Administrativo | ✅ Concluído |
| 4 | [Organizador de arquivos](04-organizador-arquivos/) | Administrativo | ✅ Concluído |
| 5 | [Geração de documentos (Word/PDF)](05-geracao-documentos/) | Administrativo | ✅ Concluído |
| 6 | [Controle de estoque com alerta](06-controle-estoque/) | Logística | ✅ Concluído |
| 7 | [Rastreamento de encomendas](07-rastreamento-encomendas/) | Logística | ✅ Concluído |
| 8 | [Rotas e fretes](08-rotas-fretes/) | Logística | ✅ Concluído |
| 9 | [Conferência de NF-e em XML](09-conferencia-nfe-xml/) | Logística | ✅ Concluído |
| 10 | Dashboard logístico | Logística | 🔜 Em breve |

## 🛠️ Tecnologias

Python 3, pandas, openpyxl, smtplib, python-dotenv, fpdf2, pdfplumber, pathlib/shutil, python-docx, reportlab, sqlite3, requests, matplotlib, OR-Tools, xml.etree e outras bibliotecas que serão adicionadas a cada projeto.

## ▶️ Como rodar um projeto

Entre na pasta do projeto e siga o README dela. Em geral:

```bash
cd 01-relatorio-mensal-excel
pip install -r requirements.txt
python gerar_dados.py
python relatorio_mensal.py
```

## ✅ Padrão de qualidade

Todo projeto passa pelo [checklist de conclusão](CHECKLIST-MODELO.md) antes de ser marcado como concluído.
