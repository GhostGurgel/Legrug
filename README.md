# Legrug — Sistema de Gestão de Torrefação (v1.0.0)

Sistema desktop offline para administração operacional da **Grão a Dois Torrefação**, substituindo cadernos físicos e planilhas manuais por um fluxo completo e automatizado:

* **📋 Quadro Operacional Mensal Colorido:** Lançamento de café verde com cálculo em tempo real, congelamento de preço unitário e status em 1 clique (**Vermelho** = `Para Fazer`, **Amarelo** = `Feito`, **Azul Claro** = `Pago`).
* **👥 Gestão de Clientes & 💲 Tabela de Preços:** Cadastro de clientes avulsos e mensalistas, além de serviços parametrizáveis por kg de café verde.
* **💰 Faturamento em Lote & Nota Personalizada (HTML/CSS/JS ➔ PDF):** Fechamento consolidado mensal com baixa atômica em lote e nota A4 estilizada com a identidade oficial **Grão a Dois Hunters**, chave PIX editável e fallback seguro.
* **📊 Relatórios Gerenciais + Excel (CSV):** Faturamento bruto mês a mês, ranking de clientes, distribuição por tipo de serviço e exportação CSV UTF-8 compatível com Excel.
* **🔥 Rendimento de Torra (Quebra %):** Módulo desacoplado para apuração de perda de peso pós-torra sem interferir na cobrança.
* **🛡️ Backup & Restauração em 1 Clique:** Snapshots atômicos via SQLite `VACUUM INTO`, download `.db` e restauração com cópia preventiva automática.

---

## 🛠️ Stack Tecnológica

* **Linguagem / Backend:** Python 3 (Clean Architecture, `decimal.Decimal` para valores monetários e pesos de balança).
* **Banco de Dados:** SQLite (SQL via driver nativo `sqlite3`, arquivo local `torrefador.db`, modo WAL atômico).
* **Interface Gráfica (Desktop):** HTML5 + CSS3 + JavaScript (empacotado para Windows com `pywebview`).
* **Motor de Nota de Cobrança:** Templates HTML/CSS/JS personalizáveis pelo usuário na pasta `src/presentation/print_templates/`, exportados para PDF.
* **Qualidade e Testes:** `pytest`, `pytest-cov`, `ruff` e `mypy`.

---

## 📂 Estrutura de Diretórios

```
TorrefadorADM/
├── .ai/                       # Comandos e artefatos de memória do framework AI-SDLC (DNA, Backlog, Roadmap, Guia, Journal)
├── Assets/                    # Logo, identidade visual e planilha original de referência
├── src/                       # Código-fonte da aplicação
│   ├── config.py              # Diretórios, banco e caminhos da aplicação
│   ├── domain/                # Camada de Domínio Pura (Entidades, Enums, Interfaces)
│   │   ├── models/            # Dataclasses de negócio
│   │   ├── enums/             # StatusServico (ParaFazer, Feito, Pago)
│   │   └── repositories/      # Interfaces abstratas
│   ├── application/           # Camada de Aplicação (Casos de Uso e DTOs)
│   │   ├── use_cases/         # Orquestração das regras de negócio
│   │   └── dtos/              # Objetos de transferência de dados
│   ├── infrastructure/        # Camada de Infraestrutura (SQLite, Exportação PDF)
│   │   ├── database/          # Conexão e scripts SQL do SQLite
│   │   ├── repositories/      # Implementações concretas dos repositórios
│   │   └── pdf/               # Motor de conversão HTML para PDF
│   └── presentation/          # Camada de Apresentação Desktop (HTML/CSS/JS)
│       ├── app.py             # Ponto de entrada da aplicação
│       ├── templates/         # Telas da interface gráfica
│       ├── static/            # Folhas de estilo (CSS) e scripts (JS)
│       └── print_templates/   # Modelos editáveis da Nota de Cobrança
├── tests/                     # Bateria de testes automatizados
│   ├── unit/                  # Testes unitários puros de domínio
│   └── integration/           # Testes de integração com SQLite e arquivos
├── requirements.txt           # Dependências de produção
├── requirements-dev.txt       # Dependências de desenvolvimento e testes
├── pyproject.toml             # Configuração do pytest, ruff e mypy
├── .gitignore                 # Arquivos ignorados pelo controle de versão
└── README.md                  # Este documento
```

---

## 🚀 Como Configurar e Executar

### 1. Pré-Requisitos
* Python 3.10 ou superior instalado no Windows (validado em Python 3.12).

### 2. Executar o Aplicativo Imediatamente
* **Pelo Executável (Duplo Clique no Windows):** basta executar `legrug.exe` na raiz do projeto.
* **Ou pelo terminal Python (Zero Dependências Externas):**
```powershell
python -m src.presentation.app
```
O sistema iniciará o servidor local em `http://127.0.0.1:8080` e abrirá automaticamente o **Legrug** no navegador (ou em janela nativa caso `pywebview` esteja instalado).

### 2.1. Como Gerar/Recompilar o `legrug.exe` (Janela Nativa Windows)
```powershell
pip install pywebview pyinstaller
python -m PyInstaller --noconfirm --onefile --windowed --name legrug --add-data "src/presentation/templates;src/presentation/templates" --add-data "src/presentation/static;src/presentation/static" --add-data "src/presentation/print_templates;src/presentation/print_templates" legrug_launcher.py
Copy-Item dist\legrug.exe .\legrug.exe -Force
```

### 3. Importar Dados Históricos da Planilha (Opcional)
Para consolidar clientes, tabela de preços e ordens históricas a partir de `Assets/Exemplo Planilha.xlsx`:
```powershell
python -m src.infrastructure.database.import_complete_from_excel
```

### 4. Ambiente Virtual e Dependências de Desenvolvimento (Testes / Qualidade)
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
```

---

## 🧪 Testes e Ferramentas de Qualidade

### Executar Testes Automatizados
```powershell
pytest
```

### Executar com Cobertura de Código
```powershell
pytest --cov=src --cov-report=term-missing
```

### Validação de Qualidade de Código (Linting & Formatação)
```powershell
ruff check .
ruff format --check .
```

### Verificação Estática de Tipos
```powershell
mypy src
```

---

## 📜 Governança do Projeto
Este repositório é governado pelo ciclo **AI-SDLC**. Antes de implementar qualquer código ou manutenção, consulte os artefatos de memória centralizados em `.ai/`:
1. `.ai/PROJECT_DNA.md`: Decisões arquiteturais, restrições e regras invioláveis.
2. `.ai/PRODUCT_BACKLOG.md`: Histórias de usuário e critérios de aceite.
3. `.ai/IMPLEMENTATION_PLAN.md`: Cronograma e divisão das Sprints.
4. `.ai/AI_EXECUTION_GUIDE.md`: Diretrizes técnicas para desenvolvimento orientado por IA.
5. `.ai/ENGINEERING_JOURNAL.md`: Diário de engenharia, lições aprendidas e débitos técnicos.
