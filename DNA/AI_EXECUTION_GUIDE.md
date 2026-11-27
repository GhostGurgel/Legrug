# AI_EXECUTION_GUIDE.md — TorrefadorADM

**Projeto:** TorrefadorADM  
**Versão:** 1.0.0  
**Data:** 27/11/2026  
**Público-Alvo:** Modelos de Inteligência Artificial e Desenvolvedores que implementarão as sprints e manutenções do projeto.

---

## 1. Regras Arquiteturais Invioláveis (Hard Constraints)

Toda IA que for gerar ou modificar código neste projeto DEVE obedecer rigorosamente às seguintes diretrizes:

1. **Isolamento de Domínio:** A camada de Domínio (`domain`) NUNCA deve referenciar bibliotecas de interface gráfica (HTML/CSS/JS/pywebview), frameworks web ou geradores de PDF. Ela deve conter apenas módulos Python puros com classes, dataclasses, regras de negócio e validações.
2. **Cálculos Financeiros Imutáveis na Ordem de Serviço:** Ao criar uma `OrdemServico`, o preço unitário por kg do serviço no momento do lançamento DEVE ser copiado/congelado na ordem. NUNCA faça join direto buscando apenas o preço atual do serviço para calcular o total de ordens antigas, pois uma alteração de tabela no futuro corromperia o histórico financeiro da empresa.
3. **Cálculo por KG Verde:** Toda regra de precificação de serviço tem como fator multiplicador o **peso em kg de café verde (cru)** de entrada. O peso pós-torra (se preenchido no módulo de rendimento) serve estritamente para cálculo de quebra/rendimento, NUNCA para a fórmula da cobrança padrão.
4. **Zero SGBD Externo:** É terminantemente proibido adicionar dependências de conexão para servidores MySQL, PostgreSQL ou SQL Server. O armazenamento é local via SQLite embutido (`sqlite3`).
5. **Atomicidade da Baixa em Lote:** O fechamento mensal de faturas para grandes clientes com múltiplos serviços deve ser executado sob uma transação única de banco de dados (`BEGIN TRANSACTION` / context manager do sqlite3). Ou todos os serviços selecionados mudam para `PAGO`, ou nenhum muda.
6. **Desacoplamento do Template HTML:** O template da nota de serviço em HTML/CSS/JS deve residir em arquivos editáveis pelo usuário no disco (ex.: pasta `templates/`). O sistema deve realizar a injeção de dados via substituição de placeholders ou contexto JSON sem obrigar recompilação do software.

---

## 2. Processo de Implementação de Novas Funcionalidades

Para desenvolver qualquer funcionalidade prevista no `PRODUCT_BACKLOG.md`:

### Passo 1: Análise Pré-Código
Antes de escrever código, anuncie:
1. O plano de execução passo a passo.
2. A lista exata de arquivos que serão criados ou modificados.
3. A identificação de riscos técnicos ou operacionais.
4. Aguarde a confirmação quando o fluxo exigir validação.

### Passo 2: Estruturação em Camadas
Implemente sempre na seguinte ordem:
1. **Domain (`domain/`):** Modelos/Dataclasses, Enums (ex.: `StatusServico.PARA_FAZER`, `StatusServico.FEITO`, `StatusServico.PAGO`), Interfaces e Regras de Validação.
2. **Infrastructure (`infrastructure/`):** Esquema SQL do SQLite, repositórios de dados e adaptadores de PDF.
3. **Application (`application/`):** Casos de uso / Serviços de aplicação (orquestração dos fluxos de negócio).
4. **Presentation (`presentation/` ou `ui/`):** Interface em HTML/CSS/JS e camada de integração com a aplicação desktop.

---

## 3. Padrões de Código e Convenções

* **Linguagem / Plataforma:** Python 3 + HTML5 / CSS3 / JavaScript + SQLite (SQL).
* **Nomenclatura Python:**
  * Módulos e Funções: `snake_case` (ex.: `calcular_valor_total()`, `obter_ordens_por_mes()`).
  * Classes: `PascalCase` (ex.: `OrdemServico`, `ClienteRepository`).
  * Constantes e Enums: `UPPER_SNAKE_CASE` (ex.: `StatusServico.PARA_FAZER`).
* **Tratamento de Moeda e Decimais:**
  * Utilize estritamente `decimal.Decimal` da biblioteca padrão do Python para valores monetários e pesos de café.
  * NUNCA utilizar `float` para moeda ou cálculos de cobrança.
* **Cores de Status na Interface:**
  * `Para Fazer`: Destaque Vermelho Suave (`#FFEBEE` / borda `#E53935`), texto com alto contraste.
  * `Feito`: Destaque Amarelo Suave (`#FFFDE7` / borda `#FDD835`), texto legível.
  * `Pago`: Destaque Azul Claro Suave (`#E1F5FE` / borda `#039BE5`), texto legível.

---

## 4. Processo de Testes e Validação

Toda entrega deve validar:
1. **Cálculo da OS:** `ValorTotal = (PesoKg * PrecoKg) - Desconto`. Testar valores com desconto nulo, desconto em valor e desconto percentual.
2. **Congelamento de Histórico:** Alterar o preço de um serviço na tabela de preços e verificar se ordens passadas mantiveram o valor registrado na data de criação.
3. **Fechamento em Lote:** Selecionar 5 serviços de um mesmo cliente, aplicar fechamento e verificar se a transação garantiu que todos os 5 passaram simultaneamente para `Pago`.
4. **Resiliência do Template:** Testar o gerador de notas com ausência de template externo e verificar se o template de fallback embutido gera o PDF perfeitamente.

---

## 5. Processo de Revisão e Documentação

Ao concluir qualquer alteração:
1. Verifique se foram gerados débitos técnicos. Caso tenham sido gerados, registre-os em `.ai/ENGINEERING_JOURNAL.md`.
2. Se uma User Story foi concluída, atualize o status no `.ai/PRODUCT_BACKLOG.md`.
3. Verifique se houve desvio arquitetural em relação ao `.ai/PROJECT_DNA.md`.

---

## 6. Checklist de Conclusão de Tarefa (Definition of Done)

Antes de considerar uma tarefa ou sprint encerrada, a IA deve validar este checklist:

- [ ] O código compila sem warnings e sem erros.
- [ ] O banco de dados SQLite cria e atualiza tabelas automaticamente sem intervenção manual do usuário.
- [ ] A camada de domínio está 100% livre de referências a frameworks de terceiros ou UI.
- [ ] O cálculo financeiro utiliza estritamente o tipo `decimal`.
- [ ] A interface aplica corretamente as cores semânticas para os 3 status de serviço.
- [ ] O arquivo `.ai/PRODUCT_BACKLOG.md` reflete o estado atualizado das histórias.
- [ ] Nenhuma dependência externa não autorizada foi adicionada ao projeto.
