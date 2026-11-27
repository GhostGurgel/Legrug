# ENGINEERING_JOURNAL.md — TorrefadorADM

**Projeto:** TorrefadorADM (Grão a Dois Torrefação)  
**Data:** 27/11/2026  
**Autor:** Auditor Técnico & Revisor de Sprint (AI-SDLC)

---

## 1. Problemas Encontrados e Soluções

### P-01: Ausência de Ambiente Python Configurado no PATH do Windows
* **Descrição:** O interpretador Python padrão não estava mapeado no PATH do usuário (retornava alias da Windows Store).
* **Causa:** Máquina Windows sem associação explícita do binário ou dependência de instalação pelo usuário via Microsoft Store / winget.
* **Solução:** O servidor HTTP REST local e a persistência foram desenvolvidos estritamente sob módulos da **Standard Library** do Python 3 (`http.server`, `sqlite3`, `decimal`, `json`, `pathlib`), permitindo que a aplicação execute com zero dependências externas ou via ambiente virtual assim que ativado.

---

## 2. Restrições e Conhecimentos Descobertos

### R-01: Identidade Visual e Marca Própria ("Grão a Dois")
* **Descrição:** Identificada a inclusão da pasta `Assets/` contendo `logo grão a dois g2.jpg`, `Cores e Identidade Visual.png` e `Exemplo Planilha.xlsx`.
* **Impacto:** O sistema deixa de ser um genérico e adota a identidade da torrefação **Grão a Dois**. As cores semânticas da interface e os templates da nota de cobrança devem obrigatoriamente incorporar este logotipo e a paleta oficial da marca nas próximas sprints.

### R-02: Isolamento da Pasta de Assets
* **Descrição:** Os arquivos em `Assets/` são dados sensíveis de produção/modelo do usuário e devem ser apenas consultados (leitura), nunca sobrescritos ou movidos sem autorização.

---

## 3. Lições Aprendidas

### L-01: Precisão Decimal no SQLite
* **Contexto:** Lançamento de pesos com casas decimais (ex.: 59,5 kg) e precificação monetária.
* **Aprendizado:** No SQLite, salvar valores monetários como `TEXT` preserva 100% da precisão do `decimal.Decimal` em Python, eliminando qualquer distorção de ponto flutuante do tipo `REAL/FLOAT`.
* **Aplicação Futura:** Todas as novas colunas financeiras e de pesagem (especialmente no módulo de rendimento pós-torra da Sprint 4) devem manter este mesmo padrão de mapeamento.

---

## 4. Débitos Técnicos

| ID | Descrição | Motivo da Decisão | Prioridade | Plano de Tratamento |
| :--- | :--- | :--- | :--- | :--- |
| **DT-01** | Paginação na Listagem de Clientes | Para a Sprint 1, a base inicial comporta dezenas de clientes sem impacto perceptível. | Baixa | Adicionar `LIMIT/OFFSET` ou paginação virtual quando o volume ultrapassar 200 clientes. |
| **DT-02** | Extração e Sincronização dos Serviços da Planilha Real | A planilha modelo foi adicionada no final da Sprint 1 em `Assets/Exemplo Planilha.xlsx`. | Média | Analisar as abas da planilha na Sprint 2 para pré-carregar os nomes reais dos serviços da torrefação no banco SQLite. |
