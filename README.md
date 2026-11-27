# TorrefadorADM — Sistema de Gestão de Torrefação

Sistema desktop para administração operacional de torrefação de café, precificação automatizada por kg verde, controle visual de ordens de serviço (Para Fazer, Feito, Pago), fechamento mensal com baixa em lote para grandes clientes, emissão de notas personalizadas (HTML/CSS/JS exportadas para PDF) e relatórios gerenciais de faturamento.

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
├── .ai/                       # Comandos e regras do framework AI-SDLC
├── DNA/                       # Artefatos consolidados (DNA, Backlog, Roadmap, Guia)
│   ├── PROJECT_DNA.md
│   ├── PRODUCT_BACKLOG.md
│   ├── IMPLEMENTATION_PLAN.md
│   └── AI_EXECUTION_GUIDE.md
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

### 2. Executar o Aplicativo Imediatamente (Zero Dependências Externas)
A aplicação principal opera sobre a biblioteca padrão do Python (`http.server`, `sqlite3`, `decimal`):
```powershell
python -m src.presentation.app
```
O sistema iniciará o servidor local em `http://127.0.0.1:8080` e abrirá automaticamente a interface no navegador (ou em janela nativa caso `pywebview` esteja instalado).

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
Este repositório é governado pelo ciclo **AI-SDLC**. Antes de implementar qualquer código ou funcionalidade de sprint, consulte os artefatos de memória em `DNA/` ou `.ai/`:
1. `PROJECT_DNA.md`: Decisões arquiteturais, restrições e regras invioláveis.
2. `PRODUCT_BACKLOG.md`: Histórias de usuário e critérios de aceite.
3. `IMPLEMENTATION_PLAN.md`: Cronograma e divisão das Sprints.
4. `AI_EXECUTION_GUIDE.md`: Diretrizes técnicas para desenvolvimento orientado por IA.
