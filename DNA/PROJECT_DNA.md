# PROJECT_DNA.md — TorrefadorADM

**Versão:** 1.0.0  
**Data de Criação:** 27/11/2026  
**Status:** Aprovado  
**Contexto Operacional:** Torrefação de Café (Gestão de Serviços, Faturamento e Relatórios)

---

## 1. Visão do Projeto
O **TorrefadorADM** é um sistema desktop para ambiente Windows projetado para modernizar e substituir integralmente o uso de cadernos físicos e planilhas manuais na operação diária de uma torrefação de café prestadora de serviços. 

O software centraliza a recepção do café verde, a precificação automatizada baseada em tabela parametrizável por kg, o acompanhamento do ciclo de vida das ordens de serviço (Para Fazer, Feito, Pago), a consolidação mensal de cobrança com baixa em lote para grandes clientes, a emissão de notas de serviço personalizadas (renderizadas via HTML/CSS/JS e exportadas para PDF) e a geração instantânea de relatórios de faturamento e volume torrado.

---

## 2. Objetivos

### 2.1. Objetivos Primários (Imediatos)
* **Eliminar o esquecimento e retrabalho:** Extinguir a barreira entre o registro operacional físico (caderno) e a planilha financeira, permitindo lançamento direto no computador.
* **Agilidade na Cobrança:** Reduzir o tempo de fechamento e emissão de notas de serviço de horas para poucos cliques.
* **Faturamento Consolidado em Lote:** Permitir que grandes clientes acumulem serviços ao longo do mês e recebam uma fatura única consolidada com baixa simultânea de status.
* **Transparência e Personalização:** Fornecer ao cliente final uma nota de cobrança visualmente profissional e personalizável (baseada em template HTML/CSS/JS exportável para PDF).
* **Visibilidade Gerencial:** Gerar instantaneamente o faturamento bruto mensal, volume de café torrado e histórico analítico por cliente.

### 2.2. Objetivos Secundários (Evolutivos)
* **Controle de Rendimento/Quebra:** Registrar em módulo desacoplado o peso pós-torra para auditoria de perda de massa do café.
* **Extensibilidade Comercial:** Manter o núcleo de regras de negócio independente da interface desktop, viabilizando transição futura para modelo multi-tenant / SaaS sem reescrita de regras.

---

## 3. Drivers Arquiteturais

A priorização dos atributos de qualidade e drivers do projeto, acordada com o stakeholder:

1. **Tempo de Entrega e Usabilidade Imediata (P1 - Máxima):** O sistema deve estar operacional o mais rápido possível, com interface intuitiva para operadores sem necessidade de treinamento complexo.
2. **Simplicidade Operacional e Custo Zero de Infraestrutura (P2):** Instalação local em máquina única Windows, sem necessidade de servidores externos, instâncias pagas na nuvem ou serviços pesados em background.
3. **Integridade e Confiabilidade dos Dados (P3):** Dados persistidos com segurança localmente, tolerante a desligamentos bruscos, com rotina descomplicada de backup em 1 clique.
4. **Manutenibilidade e Modularidade (P4):** Arquitetura desacoplada (Clean Architecture / Domínio Isolado), garantindo que a evolução futura para web/SaaS reaproveite as regras de negócio.
5. **Performance (P5):** Inicialização instantânea (< 2s) e consultas locais velozes para bases de dados típicas de torrefação (milhares de registros anuais).

---

## 4. Restrições Invioláveis

| ID | Restrição | Justificativa |
| :--- | :--- | :--- |
| **RES-01** | **Ambiente Windows Monousuário** | O software roda localmente em 1 computador desktop no escritório/administração da torrefação. |
| **RES-02** | **Operação 100% Offline** | O sistema não pode depender de conexão com a internet para cadastrar, calcular ou operar no dia a dia. |
| **RES-03** | **Cobrança por KG de Café Verde** | O valor dos serviços é estritamente calculado com base no peso de entrada (café cru/verde). |
| **RES-04** | **Tabela de Preços Parametrizável** | Tipos de serviços e valores por kg devem ser editáveis livremente pelo usuário via sistema. |
| **RES-05** | **Nota em Template HTML/CSS/JS exportada em PDF** | O design da nota de cobrança deve ser customizável via código web (HTML/CSS) e exportado em documento PDF de alta fidelidade. |
| **RES-06** | **Zero Dependência de SGBD Externo** | Proibido exigir instalação de PostgreSQL, MySQL, SQL Server ou Docker na máquina do usuário. O banco de dados deve ser embutido (ex.: SQLite). |

---

## 5. Decisões por Dimensão

### Dimensão 1 — Escopo e Propósito
* **Dor Central:** Perda de registros no caderno físico, lentidão extrema para consolidar ordens e emitir faturas manuais, e falta de relatórios agregados mensais.
* **Ciclo de Vida:** Sistema de gestão interna de missão crítica para a operação da empresa, com design limpo para futura comercialização.

### Dimensão 2 — Domínio de Negócio
* **Entidades Principais:** `Cliente`, `TipoServico`, `OrdemServico` (OS / Lote), `ItemServico`, `FaturaCobranca` (Consolidação), `RegistroRendimento` (Opcional/Desacoplado).
* **Ciclo de Estados da OS:**
  * `PARA_FAZER` (Destaque visual: Vermelho)
  * `FEITO` (Destaque visual: Amarelo)
  * `PAGO` (Destaque visual: Azul Claro)
* **Modelos de Cobrança:**
  * *Avulso:* Pagamento imediato por serviço/lote.
  * *Consolidado Mensal (Grandes Clientes):* Múltiplos serviços com status `FEITO` são agrupados em uma fatura mensal, gerando a nota consolidada e alterando todos os itens para `PAGO` em lote.

### Dimensão 3 — Restrições Não Negociáveis
* Banco de dados local em arquivo único (`torrefador.db`), com compatibilidade nativa com sistema operacional Windows.

### Dimensão 4 — Atores e Segurança
* **Ator Único:** Operador/Administrador da torrefação.
* **Segurança:** Acesso local direto; proteção do arquivo de banco contra corrupção via transações ACID (Write-Ahead Logging - WAL).

### Dimensão 5 — Experiência de Uso
* Interface limpa em tela cheia ou janela maximizada, campos com foco automático, navegação facilitada por teclado e tabela com visualização colorida idêntica à semântica da planilha original.

### Dimensão 6 — Dados
* **Armazenamento:** SQLite embutido.
* **Estratégia de Backup:** Botão dedicado na interface que gera cópia consistente do banco de dados com carimbo de data/hora (`backup_torrefacao_YYYYMMDD_HHMMSS.db`) em diretório escolhido pelo usuário (pasta local, OneDrive, Google Drive ou pendrive).

### Dimensão 7 — Processamento
* Processamento local síncrono para cálculos financeiros e transações de banco.
* Renderização assíncrona/em segundo plano para compilação do template HTML e conversão para arquivo PDF para não travar a UI.

### Dimensão 8 — Conectividade e Resiliência
* Sem dependências de rede. Tolerante a quedas de energia: cada transação de OS ou pagamento é imediatamente confirmada em disco no SQLite.

### Dimensão 9 — Ecossistema Externo
* Nenhum serviço de terceiros pago obrigatório. A geração de PDF utilizará engine local (ex.: WebView2 nativo do Windows ou biblioteca embutida).

### Dimensão 10 — Cultura Técnica
* O código deve ser simples, altamente legível, com separação clara de responsabilidades, facilitando manutenções futuras sem requerer conhecimentos exóticos.

### Dimensão 11 — Operação e Observabilidade
* Logs simples em arquivo de texto local (`logs/torrefador.log`) para diagnóstico de eventuais erros de runtime, com rotação semanal.

### Dimensão 12 — Atributos de Qualidade
* Foco estrito em robustez, simplicidade de uso e resposta imediata na digitação.

---

## 6. Arquitetura Lógica

O sistema adota o padrão **Clean Architecture / Monólito Modular Desacoplado**:

```
┌────────────────────────────────────────────────────────┐
│               Camada de Apresentação                   │
│   (UI Windows Desktop: Telas, Formulários, Tabelas)    │
└──────────────────────────┬─────────────────────────────┘
                           │
┌──────────────────────────▼─────────────────────────────┐
│               Camada de Aplicação                      │
│   (Casos de Uso: RegistrarOS, FecharFatura, Relatorio) │
└──────────────────────────┬─────────────────────────────┘
                           │
┌──────────────────────────▼─────────────────────────────┐
│                 Camada de Domínio                      │
│  (Entidades, Regras de Preço, Status, Validações Puras)│
└──────────────────────────▲─────────────────────────────┘
                           │
┌──────────────────────────┴─────────────────────────────┐
│              Camada de Infraestrutura                  │
│ (SQLite / Repositórios / Renderizador HTML / Gerador PDF)
└────────────────────────────────────────────────────────┘
```

* **Domínio:** Não possui dependência de frameworks ou bibliotecas externas. Contém entidades (`OrdemServico`, `Cliente`, `TipoServico`, `Fatura`) e regras de cálculo de valores e descontos.
* **Aplicação:** Orquestra os fluxos (ex: "FaturarServicosEmLote", "GerarRelatorioFaturamentoMensal").
* **Infraestrutura:** Implementa o acesso ao banco SQLite via driver nativo `sqlite3` (ou ORM leve) e implementa a renderização de template HTML e emissão do PDF.
* **Apresentação:** Interface gráfica desktop amigável ao operador da torrefação.

---

## 7. Arquitetura Física

* **Executável Único:** Aplicação executada diretamente no Windows.
* **Banco de Dados:** Arquivo local `torrefador.db` armazenado no diretório de dados da aplicação (`%APPDATA%/TorrefadorADM/` ou na raiz da aplicação em modo portátil).
* **Pasta de Templates:** Subpasta `templates/` contendo `nota_servico.html`, `nota_servico.css` e `nota_servico.js`, permitindo customização do layout da nota sem recompilar o executável.
* **Saída de Documentos:** Pasta padrão `notas_fiscais/` ou `documentos/` configurável pelo usuário para salvar os PDFs gerados.

---

## 8. Stack Tecnológica Justificada

| Componente | Tecnologia Escolhida | Justificativa |
| :--- | :--- | :--- |
| **Linguagem / Backend** | **Python 3** | Linguagem solicitada pelo usuário, alta produtividade, suporte nativo a SQLite, bibliotecas robustas para processamento de dados e geração de documentos. |
| **Interface de Usuário (UI)** | **HTML5 + CSS3 + JavaScript (via Desktop App / pywebview ou FastAPI + WebView local)** | Interface moderna, flexível e intuitiva para o operador da torrefação; permite estilização rica com suporte nativo a cores de status (vermelho, amarelo, azul claro) e reaproveita as tecnologias de layout web. |
| **Banco de Dados (SQL)** | **SQLite (SQL) via `sqlite3` nativo** | Zero configuração de servidor externo, arquivo único portável local (`torrefador.db`), suporte ACID com WAL mode, perfeito para uso monousuário e backups atômicos. |
| **Motor de Nota Customizada** | **HTML5 + CSS3 + JavaScript** | Atende rigorosamente ao requisito de nota estilizada, visualmente moderna e customizável pelo usuário. |
| **Motor de Exportação PDF** | **Python (WeasyPrint, Playwright ou Chromium/WebView2 print-to-pdf)** | Conversão de alta fidelidade do template HTML/CSS em arquivo PDF pronto para envio ou impressão. |

---

## 9. Estratégia de Segurança e Dados
* **Privacidade Local:** Todos os dados de clientes, valores e serviços ficam exclusivamente armazenados no computador da torrefação.
* **Prevenção de Corrupção:** SQLite operando com modo `PRAGMA journal_mode = WAL;` e `PRAGMA synchronous = NORMAL;`, garantindo integridade mesmo em desligamento repentino.
* **Rotina de Backup:** Exportação física de snapshot atômico do banco (`VACUUM INTO 'caminho_backup.db'`).

---

## 10. Riscos e Mitigações

| Risco | Impacto | Mitigação |
| :--- | :--- | :--- |
| Perda de dados por quebra do computador Windows | Crítico | Alerta visual na UI sugerindo backup semanal ou exportação direta para pasta de nuvem sincronizada (OneDrive/Google Drive). |
| Alteração indevida de histórico ao editar preços | Médio | Cada `OrdemServico` congela o valor unitário por kg no momento do lançamento, mantendo o histórico inalterado mesmo que a tabela de preços mude no futuro. |
| Falhas na renderização do PDF personalizado | Médio | Validador sintático de template com fallback para template padrão embutido caso o usuário danifique o arquivo HTML/CSS customizado. |

---

## 11. Trade-offs Aceitos
* **Local Desktop vs Web/Nuvem:** Optou-se pela solução desktop local imediata para atender a prioridade 1 (rapidez de entrega e substituição do caderno sem custos de hospedagem), postergando infraestrutura em nuvem para a fase comercial futura.
* **HTML/CSS para PDF vs Relatório Rígido:** Renderizar via HTML traz maior flexibilidade estética e customização para o usuário, ao custo de exigir um motor de conversão HTML->PDF na infraestrutura local.
