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

### P-03: 42 Clientes Órfãos/Duplicados Remanescentes após Reimportação (Em Aberto — DT-03)
* **Descrição:** Ao executar `import_complete_from_excel.py` após `seed_from_excel.py`, a tabela `ordens_servico` foi limpa e recriada corretamente com 493 ordens vinculadas aos 128 clientes consolidados, mas os 42 registros antigos de nomes não unificados na tabela `clientes` (ex.: `Adriano`, `Breno`, `Eliany`, `Claudineia`, `Cludineia`, `Comine`, `Edim`, `Graciele`) permaneceram na base sem nenhuma ordem vinculada (totalizando 170 clientes em vez de 128).
* **Causa:** O script `import_complete_from_excel.py` executou `DELETE FROM ordens_servico;` sem remover os registros obsoletos da tabela `clientes`.
* **Solução Recomendada:** Executar limpeza segura dos clientes sem ordens vinculadas que constam no mapa de aliases e unificar/remover o script obsoleto `seed_from_excel.py`.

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

---

## 4. Débitos Técnicos

| ID | Descrição | Motivo | Prioridade | Plano de Tratamento |
| :--- | :--- | :--- | :--- | :--- |
| **DT-01** | Paginação na Listagem de Clientes | Base atual tem 128 clientes consolidados; renderização ainda é instantânea. | Baixa | Adicionar paginação quando a base superar 250 clientes. |
| **DT-02** | ~~Importação Opcional de Histórico Excel~~ | Antecipada a pedido do usuário após Sprint 2. | **Concluído** | Entregue via `import_complete_from_excel.py` (493 ordens importadas). |
| **DT-03** | Limpeza de 42 clientes órfãos no SQLite e remoção de `seed_from_excel.py` | Reimportação consolidada não apagou clientes antigos da primeira carga e manteve script duplicado. | **Alta** | Remover `seed_from_excel.py`, adicionar limpeza atômica de clientes órfãos e validar contagem exata de 128 clientes antes da Sprint 3. |
| **DT-04** | Acoplamento indevido em `ordem_servico_use_cases.py` | Caso de uso importa `SqliteOrdemServicoRepository` (Infraestrutura) em vez da abstração `OrdemServicoRepository` (Domínio). | **Alta** | Adicionar `listar_com_detalhes` ao `Protocol` em `src/domain/repositories/ordem_servico_repository.py` e remover o import de `infrastructure` na camada `application`. |
| **DT-05** | Execução da suíte de testes (`pytest`) no ambiente local | Pacote `pytest` ainda não instalado no Python 3.12 do ambiente Windows. | **Média** | Instalar dependências de dev (`pip install -r requirements-dev.txt`) e rodar `pytest` + `ruff` + `mypy` antes de fechar a Sprint 3. |
