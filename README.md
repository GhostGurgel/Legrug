# Legrug — Sistema de Gestão de Torrefação (v1.3.0)

Sistema desktop offline (Windows nativo via `pywebview`) para administração operacional de torrefações de café, substituindo cadernos físicos e planilhas manuais por um fluxo completo, auditável e preparado para evolução multi-tenant:

* **📋 Quadro Operacional Mensal Colorido & Gestão Multi-Ano (`+ Novo Ano`):** Lançamento e **edição** de ordens de café verde com autocomplete e **cadastro rápido de cliente**, **desconto em `%`**, ordenação por **Data, Cliente, Serviço e Status**, seleção múltipla com **estorno em lote**, seletor de ano com criação de novos exercícios (`2027`+), congelamento de preço unitário e status em 1 clique (**Vermelho** = `Para Fazer`, **Amarelo** = `Feito`, **Azul Claro** = `Pago`).
* **👥 Gestão de Clientes & 💲 Tabela de Preços:** Cadastro, edição e desativação segura (com reativação automática) de clientes e serviços por kg de café verde, preservando 100% do histórico.
* **🎨 Perfil, Logo & Assinatura Institucional Editáveis:** Clique na logo da barra lateral para personalizar imagem da logo, **assinatura institucional da empresa**, dados cadastrais e chave PIX — aplicados automaticamente na interface e nas Notas PDF (layout A4 limpo).
* **💰 Faturamento em Lote, Rendimento na Nota & Reversão:** Pesquisa de cliente com autocomplete, desconto extra em `%`, cálculo opcional de **quebra/rendimento pós-torra** após serviço `FEITO` exibido na nota A4, baixa atômica em lote e **reversão atômica** (`PAGA` ➔ `EM ABERTO` + OS ➔ `FEITO`).
* **🔁 Exportador & Importador CSV (Migração entre Torrefações):** Exportação (diálogo nativo Windows + fallback em Downloads) e importação com backup preventivo automático para Clientes, Tabela de Preços e Ordens de Serviço.
* **📊 Relatórios Gerenciais + Excel (CSV):** Faturamento bruto mês a mês, ranking de clientes, distribuição por tipo de serviço e exportação CSV UTF-8 compatível com Excel.
* **🛡️ Integridade Contábil (Zero `DELETE`) & Auditoria (`audit_log`):** Cancelamentos operacionais de OS, faturas e serviços são executados como **estorno/desativação imutável** com trilha de auditoria consultável.
* **💾 Backup Automático Diário & Auto-Updater (GitHub Releases):** Snapshot automático diário (`auto_backup_YYYYMMDD.db`, retenção de 30 dias) via `VACUUM INTO`, restauração com cópia preventiva e **atualização em 1 clique** via GitHub Releases (100% offline-safe).
* **🏢 Fundação Multi-Tenant (`empresa_id`):** Schema migrado com tabela `empresas` e coluna `empresa_id` para suportar evolução comercial SaaS sem reescrita do domínio.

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
Legrug/
├── .github/workflows/
│   └── release.yml            # CI/CD: build automático do legrug.exe e publicação no GitHub Releases
├── legrug_launcher.py         # Ponto de entrada para empacotamento PyInstaller (legrug.exe)
├── src/                       # Código-fonte da aplicação
│   ├── config.py              # Diretórios, banco e caminhos compatíveis com PyInstaller
│   ├── shared/                # Componentes transversais (TenantContext)
│   ├── domain/                # Camada de Domínio Pura (Entidades, Enums, Interfaces)
│   │   ├── models/            # Dataclasses de negócio
│   │   ├── enums/             # StatusServico (ParaFazer, Feito, Pago) e TipoCliente
│   │   └── repositories/      # Interfaces abstratas
│   ├── application/           # Camada de Aplicação (Casos de Uso e DTOs)
│   │   ├── use_cases/         # Orquestração das regras de negócio
│   │   └── dtos/              # Objetos de transferência de dados
│   ├── infrastructure/        # Camada de Infraestrutura (SQLite, Backup, Updater, Exportação PDF)
│   │   ├── database/          # Conexão WAL, migrações v2, audit_log e BackupService
│   │   ├── repositories/      # Implementações concretas dos repositórios SQLite
│   │   ├── updater/           # Auto-Updater offline-safe via GitHub Releases
│   │   └── pdf/               # Motor de conversão HTML para PDF
│   └── presentation/          # Camada de Apresentação Desktop (HTML/CSS/JS + ThreadingHTTPServer)
│       ├── app.py             # Ponto de entrada desktop (pywebview / fallback browser)
│       ├── server.py          # API REST local e servidor de arquivos estáticos
│       ├── templates/         # Telas da interface gráfica
│       ├── static/            # Folhas de estilo (CSS) e scripts (JS)
│       └── print_templates/   # Modelos editáveis da Nota de Cobrança
├── tests/                     # Bateria de testes automatizados
│   ├── unit/                  # Testes unitários puros de domínio
│   └── integration/           # Testes de integração com SQLite, estorno e backup
├── requirements.txt           # Dependências de produção
├── requirements-dev.txt       # Dependências de desenvolvimento e testes
├── pyproject.toml             # Configuração do pytest, ruff e mypy
├── .gitignore                 # Ignora .ai/, Assets/, data/, backups/ e importadores locais
└── README.md                  # Este documento
```

---

## 🚀 Como Configurar e Executar

### 1. Pré-Requisitos
* Python 3.10 ou superior instalado no Windows (validado em Python 3.12).

### 2. Executar o Aplicativo Imediatamente
* **Pelo Executável (Duplo Clique no Windows):** basta executar `legrug.exe` na raiz do projeto (janela nativa via `pywebview`).
* **Ou pelo terminal Python (Zero Dependências Externas):**
```powershell
python -m src.presentation.app
```
O sistema aloca automaticamente uma **porta local livre exclusiva** em `http://127.0.0.1:<porta>`, executa o backup automático diário e abre o **Legrug** em janela nativa (ou no navegador padrão caso `pywebview` não esteja instalado).

### 2.1. Como Gerar/Recompilar o `legrug.exe` (Janela Nativa Windows)
```powershell
pip install pywebview pyinstaller
python -m PyInstaller --noconfirm --onefile --windowed --name legrug --icon "src/presentation/static/img/legrug.ico" --add-data "src/presentation/templates;src/presentation/templates" --add-data "src/presentation/static;src/presentation/static" --add-data "src/presentation/print_templates;src/presentation/print_templates" legrug_launcher.py
Copy-Item dist\legrug.exe .\legrug.exe -Force
```

### 3. Ambiente Virtual e Dependências de Desenvolvimento (Testes / Qualidade)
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
