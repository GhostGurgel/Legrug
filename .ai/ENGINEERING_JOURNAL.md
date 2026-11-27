# ENGINEERING_JOURNAL.md — TorrefadorADM

**Projeto:** TorrefadorADM (Grão a Dois Torrefação)  
**Última Atualização:** 27/11/2026  
**Autor:** Auditor Técnico & Revisor de Sprint (AI-SDLC)

---

## 1. Problemas Encontrados e Soluções

### P-01: Ausência de Ambiente Python Configurado no PATH do Windows (Resolvido)
* **Descrição:** Inicialmente o comando `python` apontava para o alias da Windows Store sem binário ativo. Posteriormente o Python 3.12.10 foi detectado e validado no ambiente.
* **Solução:** Toda a aplicação (API local, persistência e importador OpenXML) foi construída sobre módulos nativos da Standard Library (`http.server`, `sqlite3`, `decimal`, `json`, `zipfile`, `xml.etree.ElementTree`), garantindo execução imediata sem dependências pesadas.

### P-02: Formato de Entrada Decimal (Vírgula vs Ponto) (Resolvido)
* **Descrição:** Operadores costumam digitar decimais com vírgula (ex.: "59,5"), gerando erro de conversão direta em tipos numéricos tradicionais.
* **Solução:** Implementada sanitização no frontend e backend que converte dinamicamente vírgula para ponto antes do parse rigoroso para `decimal.Decimal`.

### P-03: 42 Clientes Órfãos/Duplicados Remanescentes após Reimportação (Resolvido na Sprint 3)
* **Descrição:** Havia 42 registros antigos não unificados na tabela `clientes` sem ordens vinculadas.
* **Solução Aplicada:** Limpeza executada no `torrefador.db` (base agora possui exatamente 128 clientes consolidados e 0 órfãos) e script obsoleto `seed_from_excel.py` removido.

### P-04: Conexão `:memory:` no SQLite e Escala de Casas Decimais em Multiplicação (Resolvido na Sprint 3)
* **Descrição:** Durante a validação da Sprint 3, detectou-se que: (a) `DatabaseManager(":memory:")` fechava a conexão ao fim de cada `session()`, apagando o banco em memória entre chamadas de teste; e (b) `Decimal("60.00") * Decimal("5.00")` produzia 4 casas decimais (`300.0000`).
* **Solução Aplicada:** Mantida conexão persistente para `:memory:` em `connection.py` e aplicado `.quantize(Decimal("0.01"))` nas propriedades monetárias de `OrdemServico` e `FaturaCobranca`.

---

## 2. Restrições e Conhecimentos Descobertos

### R-01: Identidade Visual e Marca Própria ("Grão a Dois")
* **Descrição:** Identificada a pasta `Assets/` contendo `logo grão a dois g2.jpg`, `Cores e Identidade Visual.png` e `Exemplo Planilha.xlsx`.
* **Impacto:** O sistema incorporou o logotipo oficial e a paleta na barra lateral e nas telas operacionais; os mesmos ativos deverão compor a nota de cobrança PDF na Sprint 3.

### R-02: Congelamento Obrigatório de Preço da Ordem de Serviço
* **Descrição:** Mudanças na tabela de preços não podem reajustar o passado.
* **Impacto:** A `OrdemServico` congela o valor unitário por kg na data da entrada (`preco_unitario_congelado`), garantindo auditoria e faturamento histórico imutável.

### R-03: Semântica de Cores por Status
* **Descrição:** Validação da semântica operacional do chão de fábrica:
  * **Vermelho:** `Para Fazer` (café recebido na recepção, aguardando torra).
  * **Amarelo:** `Feito` (torrado/ensacado, aguardando retirada ou fechamento mensal).
  * **Azul Claro:** `Pago` (baixa realizada e faturado).

### R-04: Catálogo Real de Serviços e Regras de Unificação da Planilha
* **Descrição:** A planilha oficial contém 9 itens na tabela de preços (incluindo serviços de torra/moagem/empacotamento e vendas de café como `Venda GAD`, `Venda Don Bilito`, `Venda Araponga 90` e `Venda Café Verde`) e 70 variações de grafia/apelidos de clientes (como `Bonanza/Vivenci` e `Eliany Abiaty`).
* **Impacto:** A aplicação já opera com dados reais de produção (493 ordens históricas de Jan–Nov/2026, totalizando 19.129,91 kg de café verde).

---

## 3. Lições Aprendidas

### L-01: Precisão Decimal no SQLite
* **Contexto:** Lançamento de pesos e precificação monetária.
* **Aprendizado:** Salvar valores monetários como `TEXT` no SQLite preserva 100% da precisão do `decimal.Decimal` em Python, eliminando qualquer distorção de ponto flutuante do tipo `REAL/FLOAT`.

### L-02: UX no Chão de Fábrica (Cálculo em Tempo Real & 1-Click Status)
* **Contexto:** Rapidez de registro na chegada do café e na boca do torrador.
* **Aprendizado:** O cálculo automático do valor no formulário durante a digitação dos kg e o avanço de status com 1 único clique no grid aceleram a rotina e eliminam a necessidade de calculadoras e anotações em papel.

### L-03: Parse de Planilhas `.xlsx` sem Dependências Externas
* **Contexto:** Extração de 11 abas mensais e tabela de preços de `Assets/Exemplo Planilha.xlsx`.
* **Aprendizado:** O uso direto de `zipfile` + `xml.etree.ElementTree` sobre o formato OpenXML permitiu importar 493 registros com zero dependências externas (`openpyxl`/`pandas`), mantendo o projeto leve e portátil.

### L-04: Backup Atômico com `VACUUM INTO` e CSV Compatível com Excel PT-BR
* **Contexto:** Proteção de dados locais sob SQLite WAL mode e exportação de relatórios para Excel no Windows.
* **Aprendizado:** `VACUUM INTO` gera snapshots íntegros e compactados sem precisar interromper o servidor local; já o CSV gerado com BOM UTF-8 (`\ufeff`) e delimitador `;` abre diretamente no Excel em português preservando acentos e colunas.

### L-05: Manutenção Day 2 — Menu `⋮` com Portal Fixo, Exclusão Atômica de Notas e Autocomplete (27/11/2026)
* **Contexto:** Evoluções solicitadas em produção via protocolo `5_RAG.md`.
* **Aprendizado:** Renderizar o menu de ações de 3 pontinhos (`⋮`) em um portal `position: fixed` evita corte pelo `overflow-x: auto` das tabelas; na exclusão de notas emitidas (`DELETE /api/faturas/{id}`), desvincular `ordens_servico.fatura_id = NULL` na mesma transação preserva a integridade referencial e libera as ordens para refaturamento; e a remoção da pasta `DNA/` duplicada na raiz alinha 100% o repositório ao padrão oficial `.ai/`.

---

## 4. Débitos Técnicos

| ID | Descrição | Motivo | Prioridade | Plano de Tratamento |
| :--- | :--- | :--- | :--- | :--- |
| **DT-01** | Paginação na Listagem de Clientes | Base atual tem 128 clientes consolidados; renderização ainda é instantânea. | Baixa | Adicionar paginação apenas quando a base superar 250 clientes (Day 2). |
| **DT-02** | ~~Importação Opcional de Histórico Excel~~ | Antecipada a pedido do usuário após Sprint 2. | **Concluído** | Entregue via `import_complete_from_excel.py` (493 ordens importadas). |
| **DT-03** | ~~Limpeza de 42 clientes órfãos e remoção de `seed_from_excel.py`~~ | Saneado na Sprint 3 (`4bf4c58`). | **Concluído** | 128 clientes consolidados, 0 órfãos e script duplicado removido. |
| **DT-04** | ~~Acoplamento indevido em `ordem_servico_use_cases.py`~~ | Saneado na Sprint 3 (`4bf4c58`). | **Concluído** | Auditoria AST confirmou **0 violações** de Clean Architecture em `domain/` e `application/`. |
| **DT-05** | Execução da suíte via `pytest` no ambiente local | Pacote `pytest` ainda não instalado no Python 3.12 local (validação executada via scripts nativos Python). | Baixa (Day 2) | Instalar `requirements-dev.txt` quando configurar ambiente de CI/desenvolvimento contínuo. |
| **DT-06** | ~~Prevenção de re-faturamento duplicado de OS já vinculada a fatura `EMITIDA`~~ | Saneado na Sprint 4 (`3ce6886`). | **Concluído** | Ordens vinculadas a nota em aberto exibem badge `Já em Nota` e não vêm pré-marcadas. |
