# IMPLEMENTATION_PLAN.md — TorrefadorADM

**Projeto:** TorrefadorADM  
**Versão:** 1.0.0  
**Data:** 27/11/2026  
**Estratégia de Execução:** Entregas incrementais de alto valor imediato orientadas a mitigar os maiores riscos operacionais logo nas primeiras sprints.

---

## 1. Visão Geral do Roadmap

O projeto está dividido em **4 Sprints focadas**, estruturadas para transformar imediatamente o dia a dia da torrefação e atingir estabilidade operacional completa:

```
[Sprint 1: Fundação & Cadastros]
               │
               ▼
[Sprint 2: Operação & Grid Colorido de Status]
               │
               ▼
[Sprint 3: Fechamento Mensal em Lote & Nota HTML/PDF]
               │
               ▼
[Sprint 4: Painel de Relatórios, Rendimento & Backup]
```

---

## 2. Detalhamento das Sprints

### 🟢 Sprint 1: Fundação do Sistema, Persistência Local e Cadastros Base [CONCLUÍDA]
* **Status:** Concluída com sucesso (Commit `6c5859e`).
* **Meta da Sprint:** Estabelecer a arquitetura em camadas do projeto, banco SQLite embutido com migrations/criação automática de tabelas, e as telas de cadastro de Clientes e Tabela de Preços por kg verde.
* **Escopo de Histórias:**
  * Configuração da estrutura de pastas (Clean Architecture: Domain, Application, Infrastructure, UI).
  * Criação do banco SQLite com transações seguras (WAL mode).
  * `US-01.1`: Cadastro, edição e listagem de Clientes (com marcação de Mensalista/Avulso).
  * `US-01.2`: Cadastro e parametrização de Serviços e Preço por kg verde.
* **Entregáveis:**
  * Aplicação Windows executável com navegação básica.
  * CRUD completo de Clientes e Tabela de Preços funcionando no SQLite.
* **Marcos de Conclusão (Milestone M1 Alcançado):** Operador consegue cadastrar todos os seus clientes e configurar todos os preços de serviços por kg.
* **Riscos e Mitigações:**
  * *Risco:* Inconsistência na digitação de valores monetários e decimais de kg (vírgula vs ponto).
  * *Mitigação:* Máscaras e validações rigorosas na camada de apresentação e domínio.

---

### 🟢 Sprint 2: Fluxo Operacional da Torrefação (Lançamento de OS e Grid de Status) [CONCLUÍDA]
* **Status:** Concluída com sucesso (Commit `a8970cd`).
* **Meta da Sprint:** Substituir o caderninho físico e a planilha no momento da chegada do café, permitindo registrar ordens de serviço com cálculo automático de valor e acompanhamento visual por cores.
* **Escopo de Histórias:**
  * `US-02.1`: Lançamento de Ordem de Serviço (Seleção de cliente, serviço, peso verde, cálculo automático de preço, desconto e campo de anotações).
  * `US-02.2`: Grid operacional mensal com linhas destacadas por status:
    * **Vermelho:** `Para Fazer`
    * **Amarelo:** `Feito`
    * **Azul Claro:** `Pago`
  * Filtros por Mês/Ano e busca rápida por nome de cliente.
* **Entregáveis:**
  * Tela principal da torrefação com lançamento rápido de café recebido e visualização idêntica à semântica da planilha original.
* **Marcos de Conclusão (Milestone M2 Alcançado):** O caderninho físico e a planilha do Excel deixam de ser necessários para o registro diário da torrefação.
* **Riscos e Mitigações:**
  * *Risco:* Lentidão no cadastro em dias com grande volume de sacas chegando.
  * *Mitigação:* Atalhos de teclado (Enter para avançar campo) e foco automático no formulário.

---

### 🟢 Sprint 3: Faturamento, Fechamento Mensal em Lote e Emissão de Notas (HTML/CSS -> PDF) [CONCLUÍDA]
* **Status:** Concluída com sucesso (Commit `4bf4c58`).
* **Meta da Sprint:** Automatizar a cobrança avulsa e mensal consolidada com baixa em lote, e criar o motor de nota de cobrança personalizada em HTML exportada para PDF.
* **Escopo de Histórias:**
  * `US-03.1`: Fechamento e baixa individual de serviço avulso.
  * `US-03.2`: Tela de fechamento consolidado mensal para clientes grandes (seleção múltipla de itens `Feito`, cálculo do total líquido e baixa coletiva para `Pago`).
  * `US-04.1`: Template de nota em HTML/CSS/JS (com dados da torrefação, chave Pix, lista discriminada de serviços, kg, valores e total).
  * `US-04.2`: Motor de conversão do template HTML para PDF vetorial com 1 clique para envio por WhatsApp ou impressão.
* **Entregáveis:**
  * Módulo de faturamento completo com geração de PDF profissional da nota de serviço (identidade oficial Grão a Dois Hunters + fallback embutido).
* **Marcos de Conclusão (Milestone M3 Alcançado):** A montagem manual de notas de serviço e a soma no final do mês para grandes clientes está 100% automatizada.
* **Riscos e Mitigações:**
  * *Risco:* Falha de renderização caso a máquina do usuário não possua engine de PDF compatível.
  * *Mitigação:* Utilização de componente embutido (ex.: WebView2 nativo do Windows ou biblioteca local independente de browser).

---

### 🟢 Sprint 4: Relatórios Gerenciais, Módulo de Rendimento e Backup Seguro [CONCLUÍDA]
* **Status:** Concluída com sucesso — **Versão 1.0.0 completa!**
* **Meta da Sprint:** Fornecer visão executiva dos números do negócio, módulo opcional de quebra de torra e blindagem dos dados locais.
* **Escopo de Histórias:**
  * `US-05.1`: Painel de Faturamento Bruto Mensal (Total faturado pago, total pendente, volume total de café torrado no mês).
  * `US-05.2`: Relatório Analítico de Faturamento e Serviços por Cliente (histórico de volume e faturamento acumulado + exportação CSV).
  * `US-06.1`: Módulo desacoplado de Rendimento de Torra (cálculo de quebra %: verde vs torrado).
  * `US-07.1`: Rotina de Backup e Restauração local em 1 clique (geração de snapshot `.db` via `VACUUM INTO`).
* **Entregáveis:**
  * Dashboard de relatórios na tela e exportável, módulo de rendimento e sistema de backup funcional.
* **Marcos de Conclusão (Milestone M4 Alcançado):** Versão 1.0.0 estável e completa pronta para uso contínuo em produção.
* **Riscos e Mitigações:**
  * *Risco:* Corrupção de dados ao restaurar backup defeituoso.
  * *Mitigação:* Criação automática de cópia de segurança antes de aplicar qualquer restauração de arquivo.

---

## 3. Matriz de Dependências Técnicas

| Item | Depende de | Impacto se atrasar |
| :--- | :--- | :--- |
| **Banco SQLite & Migrations** | Nenhuma | Bloqueia todas as telas e persistência. |
| **Grid de Ordens de Serviço** | Cadastros de Clientes e Serviços | Impede visualização operacional. |
| **Fechamento Consolidado** | Grid e Status de OS | Impede automação do faturamento. |
| **Emissão de Nota PDF** | Fechamento e Dados da OS | Impede geração das notas para clientes. |
| **Relatórios Gerenciais** | Ordens com status e valores persistidos | Não impede operação diária, mas atrasa gestão. |

---

## 4. Critérios de Pronto (Definition of Done) para Sprints
Cada Sprint só é considerada concluída quando:
1. Todas as User Stories da sprint atendem a 100% dos seus critérios de aceite.
2. O código compila sem warnings e sem erros.
3. Não há dependências externas não autorizadas pelo `PROJECT_DNA.md`.
4. Os testes de persistência e cálculos matemáticos estão validados.
5. A documentação na pasta `.ai/` foi auditada e sincronizada.
