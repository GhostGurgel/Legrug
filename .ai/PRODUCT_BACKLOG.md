# PRODUCT_BACKLOG.md — TorrefadorADM

**Projeto:** TorrefadorADM  
**Versão:** 1.0.0  
**Data:** 27/11/2026  
**Critério de Ordenação:** Valor de Negócio Imediato (Substituição da Operação Manual -> Faturamento -> Relatórios -> Gestão)

---

## Estrutura de Épicos

* **EPIC-01: Gestão de Cadastros Essenciais (Clientes e Tabela de Preços)**
* **EPIC-02: Gestão Operacional de Serviços da Torrefação (OS e Quadro de Status)**
* **EPIC-03: Faturamento, Fechamento Mensal e Baixa em Lote**
* **EPIC-04: Motor de Nota de Cobrança Personalizada (HTML/CSS/JS -> PDF)**
* **EPIC-05: Relatórios e Indicadores Gerenciais da Torrefação**
* **EPIC-06: Módulo Opcional de Rendimento de Torra (Perda de Massa)**
* **EPIC-07: Segurança e Backup Local dos Dados**

---

## EPIC-01: Gestão de Cadastros Essenciais

### US-01.1: Cadastro e Gerenciamento de Clientes [CONCLUÍDO - Sprint 1]
* **Como** operador da torrefação,
* **Quero** cadastrar, editar e pesquisar clientes (nome, telefone/WhatsApp, tipo: Avulso ou Mensalista/Grande Cliente),
* **Para** associar as entradas de café verde e emissão de notas de cobrança.
* **Critérios de Aceite:**
  * O nome do cliente é campo obrigatório e único.
  * O cliente pode ser marcado com a flag `Mensalista` (acumula no mês) ou `Avulso` (paga por serviço).
  * Pesquisa rápida por nome com auto-completar na digitação.
* **Status:** Concluído (Domain, SQLite Repo, Use Cases, UI HTML/CSS/JS e Testes integrados)
* **Prioridade:** Must Have (P1)
* **Dependência:** Nenhuma

### US-01.2: Cadastro e Parametrização da Tabela de Preços de Serviços [CONCLUÍDO - Sprint 1]
* **Como** administrador da torrefação,
* **Quero** cadastrar os tipos de serviços (ex.: Torra Padrão, Moagem, Empacotamento, Válvula) e seus valores por kg de café verde,
* **Para** que o sistema calcule automaticamente o valor dos serviços sem depender de cálculos manuais.
* **Critérios de Aceite:**
  * Cada serviço possui: Nome, Descrição e Preço por Kg (R$/kg verde).
  * O usuário pode alterar o valor a qualquer momento sem afetar as ordens de serviço já criadas no passado.
  * O usuário pode desativar um serviço sem excluí-lo fisicamente do histórico.
* **Status:** Concluído (Domain, SQLite Repo, Use Cases, UI HTML/CSS/JS e Testes integrados)
* **Prioridade:** Must Have (P1)
* **Dependência:** Nenhuma

---

## EPIC-02: Gestão Operacional de Serviços (OS e Quadro de Status)

### US-02.1: Lançamento de Ordem de Serviço (Entrada de Café Verde) [CONCLUÍDO - Sprint 2]
* **Como** operador da torrefação,
* **Quero** registrar a entrada de café do cliente informando cliente, data, tipo de serviço, peso de café verde (kg), desconto opcional e anotações,
* **Para** substituir imediatamente o caderninho físico e a planilha.
* **Critérios de Aceite:**
  * O sistema preenche automaticamente a data atual (permitindo edição).
  * Ao selecionar o serviço e digitar o peso em kg, o valor bruto é calculado automaticamente: `PesoKg * PrecoUnitario`.
  * Se houver desconto informado (em R$ ou %), o valor final é atualizado em tempo real.
  * Campo aberto de Observações / Anotações (ex.: perfil de torra desejado, ponto da moagem, lote).
  * O status inicial padrão é `Para Fazer`.
* **Status:** Concluído (Entidade com congelamento de preço, SQLite Repo, Use Cases, Modal com cálculo em tempo real e testes)
* **Prioridade:** Must Have (P1)
* **Dependência:** US-01.1, US-01.2

### US-02.2: Visualização de Grid com Cores Semânticas de Status [CONCLUÍDO - Sprint 2]
* **Como** operador da torrefação,
* **Quero** visualizar a lista de serviços com diferenciação visual imediata por cores de status,
* **Para** identificar num relance o que está pendente, o que foi torrado e o que já está pago.
* **Critérios de Aceite:**
  * Linhas com status `Para Fazer` destacadas em **Vermelho** (ou tom suave legível com texto contrastante).
  * Linhas com status `Feito` destacadas em **Amarelo**.
  * Linhas com status `Pago` destacadas em **Azul Claro**.
  * Filtro rápido por status, mês/ano e busca por cliente.
  * Possibilidade de trocar o status de um item diretamente na listagem em 1 clique.
* **Status:** Concluído (Grid mensal idêntico à planilha, pílulas de status clicáveis 1-click, cards de resumo e filtros)
* **Prioridade:** Must Have (P1)
* **Dependência:** US-02.1

---

## EPIC-03: Faturamento, Fechamento Mensal e Baixa em Lote

### US-03.1: Fechamento Individual de Cobrança (Cliente Avulso) [CONCLUÍDO - Sprint 3]
* **Como** operador da torrefação,
* **Quero** emitir a nota de cobrança de um serviço avulso e registrar o pagamento individual,
* **Para** entregar o café torrado e dar baixa no valor recebido.
* **Critérios de Aceite:**
  * Permite abrir o visualizador da nota com os dados do serviço.
  * Ao confirmar pagamento, o status do serviço muda para `Pago` e o horário de pagamento é registrado.
* **Status:** Concluído (Botão `📄 Nota` em 1 clique por linha na aba Ordens de Serviço + registro de `pago_em`)
* **Prioridade:** Must Have (P1)
* **Dependência:** US-02.2

### US-03.2: Fechamento Consolidado Mensal com Baixa em Lote (Grandes Clientes) [CONCLUÍDO - Sprint 3]
* **Como** administrador da torrefação,
* **Quero** selecionar todos os serviços com status `Feito` de um grande cliente em um determinado mês, gerar uma fatura consolidada e marcar todos como `Pago` de uma vez,
* **Para** eliminar o processo manual de calcular e somar faturas no final do mês.
* **Critérios de Aceite:**
  * Tela de conciliação mensal filtrada por Cliente e Mês de Referência.
  * Exibição de caixas de seleção (checkboxes) para marcar/desmarcar itens a incluir na nota.
  * Exibição do resumo somatório: Total de Kg verdes, Total Bruto, Total Descontos e Total Líquido a Pagar.
  * Botão de "Gerar Nota Consolidada" que abre a nota personalizada em PDF.
  * Ação "Confirmar Pagamento em Lote" que altera atomicamente o status de todas as OSs selecionadas para `Pago`.
* **Status:** Concluído (Aba Faturamento & Notas com seleção múltipla, transação atômica SQLite e histórico de faturas)
* **Prioridade:** Must Have (P1)
* **Dependência:** US-02.2, US-03.1

---

## EPIC-04: Motor de Nota de Cobrança Personalizada (HTML/CSS/JS -> PDF)

### US-04.1: Renderização de Nota com Template HTML/CSS/JS Customizável [CONCLUÍDO - Sprint 3]
* **Como** administrador da torrefação,
* **Quero** que a nota de cobrança seja gerada a partir de um template HTML/CSS/JS que possa conter a marca da torrefação, dados de contato e dados de pagamento (Pix),
* **Para** ter uma apresentação de serviço profissional e personalizada.
* **Critérios de Aceite:**
  * Os arquivos de template (`nota_servico.html`, `nota_servico.css`, `nota_servico.js`) residem em pasta acessível na aplicação (`src/presentation/print_templates/`).
  * O sistema injeta os dados da cobrança (Nome do Cliente, Número/Data da Nota, Tabela de Serviços discriminando data, tipo, kg, valor unitário, total, e chave PIX).
  * Fallback seguro: se o template externo for corrompido, o sistema carrega o layout padrão sem quebrar.
* **Status:** Concluído (Template com identidade oficial Grão a Dois Hunters + modal de configuração PIX + fallback validado)
* **Prioridade:** Must Have (P1)
* **Dependência:** US-03.1, US-03.2

### US-04.2: Exportação Direta para Arquivo PDF [CONCLUÍDO - Sprint 3]
* **Como** operador,
* **Quero** exportar a nota gerada para PDF com 1 clique (para envio via WhatsApp ou impressão),
* **Para** compartilhar o documento finalizado com o cliente.
* **Critérios de Aceite:**
  * O PDF é gerado no formato A4 com margens corretas e fidelidade visual ao template web.
  * Opções de exportar/salvar PDF e copiar chave PIX em 1 clique.
* **Status:** Concluído (`@page { size: A4 }` + `@media print` com preservação de cores exatas e barra de exportação)
* **Prioridade:** Must Have (P1)
* **Dependência:** US-04.1

---

## EPIC-05: Relatórios e Indicadores Gerenciais

### US-05.1: Painel de Faturamento Bruto Mensal [CONCLUÍDO - Sprint 4]
* **Como** proprietário da torrefação,
* **Quero** visualizar o faturamento total acumulado no mês corrente e nos meses anteriores,
* **Para** acompanhar a saúde financeira do negócio.
* **Critérios de Aceite:**
  * Seletor de Mês e Ano.
  * Exibição de cards informativos: Total Faturado (Pago), Total a Receber (Para Fazer + Feito) e Total Geral.
  * Total de kg de café verde processados no período.
* **Status:** Concluído (Aba Relatórios com cards anuais, tabela mês a mês e gráfico de barras proporcional)
* **Prioridade:** Should Have (P2)
* **Dependência:** US-02.2, US-03.2

### US-05.2: Relatório Analítico de Faturamento e Serviços por Cliente [CONCLUÍDO - Sprint 4]
* **Como** proprietário da torrefação,
* **Quero** consultar um relatório detalhado por cliente exibindo o volume de café torrado e valor faturado por tipo de serviço,
* **Para** saber quais clientes mais torram café e quais serviços são mais requisitados.
* **Critérios de Aceite:**
  * Filtro por Cliente e intervalo de datas.
  * Tabela discriminando: Data, Tipo de Serviço, Kg Verde, Valor Cobrado, Status.
  * Totalizadores consolidados no rodapé do relatório.
  * Exportação simples da visualização para CSV/Excel ou impressão.
* **Status:** Concluído (Ranking de clientes, extrato individual, chips por tipo de serviço e download CSV UTF-8 BOM para Excel)
* **Prioridade:** Should Have (P2)
* **Dependência:** US-05.1

---

## EPIC-06: Módulo Opcional de Rendimento de Torra

### US-06.1: Registro de Peso Pós-Torra e Cálculo de Quebra (%) [CONCLUÍDO - Sprint 4]
* **Como** mestre de torra / operador,
* **Quero** registrar em aba separada o peso torrado final obtido a partir de um lote verde,
* **Para** calcular a perda percentual de massa (quebra) sem complicar a tabela financeira de serviços.
* **Critérios de Aceite:**
  * O módulo é desacoplado do fluxo de cobrança (não bloqueia o faturamento).
  * Permite vincular a uma OS existente ou registrar lote isolado.
  * Cálculo automático: `Quebra (%) = ((PesoVerde - PesoTorrado) / PesoVerde) * 100`.
* **Status:** Concluído (Aba Rendimento de Torra desacoplada com cálculo em tempo real e quebra média geral)
* **Prioridade:** Could Have (P3)
* **Dependência:** US-02.1

---

## EPIC-07: Segurança e Backup Local dos Dados

### US-07.1: Backup e Restauração em 1 Clique [CONCLUÍDO - Sprint 4]
* **Como** proprietário da torrefação,
* **Quero** fazer o backup seguro de todos os dados do sistema em um único arquivo com 1 clique,
* **Para** garantir que os dados não sejam perdidos caso o computador seja formatado.
* **Critérios de Aceite:**
  * Botão "Fazer Backup Agora" na tela de configurações.
  * Gera arquivo `.db` consistente no diretório escolhido pelo usuário com nome `backup_torrefador_DATA_HORA.db`.
  * Opção de "Restaurar Backup" a partir de um arquivo previamente gerado, com confirmação expressa de segurança.
* **Status:** Concluído (Aba Backup & Dados com `VACUUM INTO`, download `.db` e restauração com cópia preventiva automática)
* **Prioridade:** Must Have (P1)
* **Dependência:** EPIC-01, EPIC-02
