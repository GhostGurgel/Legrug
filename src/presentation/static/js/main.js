// Estado da Aplicação
const MESES = [
    { num: 1, nome: "Janeiro" },
    { num: 2, nome: "Fevereiro" },
    { num: 3, nome: "Março" },
    { num: 4, nome: "Abril" },
    { num: 5, nome: "Maio" },
    { num: 6, nome: "Junho" },
    { num: 7, nome: "Julho" },
    { num: 8, nome: "Agosto" },
    { num: 9, nome: "Setembro" },
    { num: 10, nome: "Outubro" },
    { num: 11, nome: "Novembro" },
    { num: 12, nome: "Dezembro" }
];

const state = {
    currentTab: 'ordens',
    anoAtual: new Date().getFullYear(),
    mesAtual: new Date().getMonth() + 1,
    ordens: [],
    clientes: [],
    servicos: [],
    pendentesFaturamento: [],
    faturas: []
};

// Inicialização
document.addEventListener('DOMContentLoaded', () => {
    initNavigation();
    initMonthBar();
    initKebabMenuGlobal();
    initClienteAutocomplete();
    carregarClientes();
    carregarServicos();
    carregarOrdensDoMes();
    initForms();
});

// Navegação entre Abas Laterais
function initNavigation() {
    const navItems = document.querySelectorAll('.nav-item');
    navItems.forEach(item => {
        item.addEventListener('click', () => {
            const tab = item.getAttribute('data-tab');
            navItems.forEach(i => i.classList.remove('active'));
            item.classList.add('active');
            
            document.querySelectorAll('.tab-view').forEach(view => view.style.display = 'none');
            const targetView = document.getElementById(`tab-${tab}`);
            if (targetView) targetView.style.display = 'block';
            state.currentTab = tab;

            if (tab === 'faturamento') {
                preencherSelectClientesFaturamento();
                carregarHistoricoFaturas();
            } else if (tab === 'relatorios') {
                preencherSelectClientesRelatorio();
                carregarTodosRelatorios();
            } else if (tab === 'rendimento') {
                preencherSelectClientesRendimento();
                carregarRendimentos();
            } else if (tab === 'backup') {
                carregarBackups();
                carregarAuditoria();
            }
        });
    });
}

// Barra de Meses (Estilo Planilha)
function initMonthBar() {
    const bar = document.getElementById('month-bar');
    document.getElementById('current-year-badge').innerText = state.anoAtual;

    MESES.forEach(m => {
        const btn = document.createElement('button');
        btn.className = `month-tab ${m.num === state.mesAtual ? 'active' : ''}`;
        btn.innerText = m.nome;
        btn.onclick = () => {
            document.querySelectorAll('.month-tab').forEach(b => b.classList.remove('active'));
            btn.classList.add('active');
            state.mesAtual = m.num;
            carregarOrdensDoMes();
        };
        bar.appendChild(btn);
    });
}

// ==================== ORDENS DE SERVIÇO ====================

async function carregarOrdensDoMes() {
    try {
        const res = await fetch(`/api/ordens?mes=${state.mesAtual}&ano=${state.anoAtual}`);
        const data = await res.json();
        if (data.sucesso) {
            state.ordens = data.dados;
            const mesObj = MESES.find(m => m.num === state.mesAtual);
            document.getElementById('tabela-ordens-titulo').innerText = `Serviços de ${mesObj ? mesObj.nome : ''} / ${state.anoAtual}`;
            filtrarOrdens();
            atualizarMetricasDoMes();
        }
    } catch (e) {
        console.error('Erro ao carregar ordens:', e);
    }
}

function renderizarOrdens(lista) {
    const tbody = document.getElementById('ordens-table-body');
    tbody.innerHTML = '';

    if (lista.length === 0) {
        tbody.innerHTML = `<tr><td colspan="8" style="text-align: center; color: var(--text-secondary); padding: 32px;">Nenhum serviço registrado neste mês. Clique em "+ Nova Entrada de Café" para adicionar.</td></tr>`;
        return;
    }

    lista.forEach(o => {
        const tr = document.createElement('tr');
        tr.className = `row-status-${o.status}`;

        const pillClass = `pill-${o.status}`;
        
        const rendInfo = o.peso_torrado_formatado
            ? `<div style="font-size: 11px; color: var(--accent-ochre-dark); margin-top: 2px;">🔥 ${o.peso_torrado_formatado} torrado (quebra ${o.quebra_percentual})</div>`
            : '';

        tr.innerHTML = `
            <td><strong>${o.data_entrada_formatada}</strong></td>
            <td><strong>${escapeHtml(o.cliente_nome)}</strong></td>
            <td>${escapeHtml(o.servico_nome)}${rendInfo}</td>
            <td><strong style="color: var(--accent-coffee); font-size: 14px;">${o.peso_formatado}</strong></td>
            <td><strong>${o.valor_total_formatado}</strong></td>
            <td>
                <span class="status-pill ${pillClass}" title="Clique para avançar status" onclick="ciclarStatus(${o.id}, '${o.status}')">
                    ● ${o.status_label} ↻
                </span>
            </td>
            <td><span style="font-size: 12px; color: var(--text-secondary);">${escapeHtml(o.observacoes || '-')}</span></td>
            <td style="text-align: right;">
                <button class="kebab-btn" title="Ações" onclick="abrirMenuOrdem(event, ${o.id}, ${o.cliente_id}, '${o.status}')">&#8942;</button>
            </td>
        `;
        tbody.appendChild(tr);
    });
}

function filtrarOrdens() {
    const statusFiltro = document.getElementById('filtro-status').value;
    const busca = document.getElementById('filtro-busca').value.toLowerCase().trim();

    let filtradas = state.ordens;

    if (statusFiltro) {
        filtradas = filtradas.filter(o => o.status === statusFiltro);
    }

    if (busca) {
        filtradas = filtradas.filter(o =>
            o.cliente_nome.toLowerCase().includes(busca) ||
            o.servico_nome.toLowerCase().includes(busca) ||
            (o.observacoes && o.observacoes.toLowerCase().includes(busca))
        );
    }

    renderizarOrdens(filtradas);
}

function atualizarMetricasDoMes() {
    let totalKg = 0;
    let totalPago = 0;
    let totalPendente = 0;

    state.ordens.forEach(o => {
        const kg = parseFloat(o.peso_kg_verde) || 0;
        const total = parseFloat(o.valor_total) || 0;
        totalKg += kg;

        if (o.status === 'PAGO') {
            totalPago += total;
        } else {
            totalPendente += total;
        }
    });

    document.getElementById('metric-total-kg').innerText = `${totalKg.toLocaleString('pt-BR', { minimumFractionDigits: 2, maximumFractionDigits: 2 })} kg`;
    document.getElementById('metric-total-pago').innerText = `R$ ${totalPago.toLocaleString('pt-BR', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
    document.getElementById('metric-total-pendente').innerText = `R$ ${totalPendente.toLocaleString('pt-BR', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
    document.getElementById('metric-total-lotes').innerText = state.ordens.length;
}

// 1-Click Status Toggle
async function ciclarStatus(ordemId, statusAtual) {
    let proximoStatus = 'FEITO';
    if (statusAtual === 'PARA_FAZER') proximoStatus = 'FEITO';
    else if (statusAtual === 'FEITO') proximoStatus = 'PAGO';
    else if (statusAtual === 'PAGO') proximoStatus = 'PARA_FAZER';

    try {
        const res = await fetch(`/api/ordens/${ordemId}/status`, {
            method: 'PUT',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ status: proximoStatus })
        });
        const data = await res.json();
        if (data.sucesso) {
            carregarOrdensDoMes();
        } else {
            alert(data.erro || 'Erro ao alterar status');
        }
    } catch (e) {
        console.error('Erro na alteração de status:', e);
    }
}

async function excluirOrdem(ordemId) {
    const motivo = prompt('Informe o motivo do estorno deste serviço (o histórico será preservado na auditoria):', 'Lançamento duplicado / incorreto');
    if (motivo === null) return;
    try {
        const res = await fetch(`/api/ordens/${ordemId}?motivo=${encodeURIComponent(motivo)}`, { method: 'DELETE' });
        const data = await res.json();
        if (data.sucesso) {
            mostrarToast('Serviço estornado e registrado na auditoria!');
            carregarOrdensDoMes();
        }
    } catch (e) {
        alert('Erro ao estornar ordem.');
    }
}

// Modal Nova Entrada
function abrirModalNovaOrdem() {
    const form = document.getElementById('ordem-form');
    form.reset();
    document.getElementById('ordem-data').value = new Date().toISOString().split('T')[0];

    // Limpar busca inteligente de cliente
    const buscaCli = document.getElementById('ordem-cliente-busca');
    const hiddenCli = document.getElementById('ordem-cliente');
    if (buscaCli) buscaCli.value = '';
    if (hiddenCli) hiddenCli.value = '';
    fecharSugestoesCliente();

    // Preencher select de serviços
    const selServico = document.getElementById('ordem-servico');
    selServico.innerHTML = '<option value="">Selecione o Serviço...</option>';
    state.servicos.forEach(s => {
        selServico.innerHTML += `<option value="${s.id}" data-preco="${s.preco_kg_verde}">${escapeHtml(s.nome)} — ${s.preco_formatado}/kg</option>`;
    });

    recalcularPreviaOS();
    document.getElementById('modal-ordem').style.display = 'flex';
    setTimeout(() => buscaCli?.focus(), 60);
}

function recalcularPreviaOS() {
    const selServico = document.getElementById('ordem-servico');
    const opt = selServico.options[selServico.selectedIndex];
    const precoUnitario = opt ? parseFloat(opt.getAttribute('data-preco') || 0) : 0;
    
    const pesoInput = document.getElementById('ordem-peso').value.replace(',', '.');
    const peso = parseFloat(pesoInput) || 0;

    const descInput = document.getElementById('ordem-desconto').value.replace(',', '.');
    const desconto = parseFloat(descInput) || 0;

    const bruto = peso * precoUnitario;
    const total = Math.max(0, bruto - desconto);

    if (precoUnitario > 0 && peso > 0) {
        document.getElementById('calc-preview-detalhe').innerText = `${peso.toLocaleString('pt-BR', {minimumFractionDigits: 2})} kg × R$ ${precoUnitario.toLocaleString('pt-BR', {minimumFractionDigits: 2})}/kg ${desconto > 0 ? '(- R$ ' + desconto.toLocaleString('pt-BR', {minimumFractionDigits: 2}) + ')' : ''}`;
        document.getElementById('calc-preview-total').innerText = `R$ ${total.toLocaleString('pt-BR', {minimumFractionDigits: 2, maximumFractionDigits: 2})}`;
    } else {
        document.getElementById('calc-preview-detalhe').innerText = 'Selecione o serviço e informe os kg';
        document.getElementById('calc-preview-total').innerText = 'R$ 0,00';
    }

    // Cálculo opcional de quebra / rendimento pós-torra (informativo na nota)
    const ptEl = document.getElementById('ordem-peso-torrado');
    const qPreview = document.getElementById('ordem-quebra-preview');
    if (ptEl && qPreview) {
        const ptVal = parseFloat((ptEl.value || '').replace(',', '.'));
        if (peso > 0 && ptVal > 0 && ptVal <= peso) {
            const quebraPct = (((peso - ptVal) / peso) * 100).toFixed(2).replace('.', ',');
            qPreview.innerText = `Quebra: ${quebraPct}% (${ptVal.toLocaleString('pt-BR', {minimumFractionDigits: 2})} kg)`;
            qPreview.style.color = 'var(--accent-terracotta)';
        } else if (ptEl.value && ptEl.value.trim() !== '') {
            qPreview.innerText = 'Peso pós-torra deve ser ≤ verde';
            qPreview.style.color = '#B71C1C';
        } else {
            qPreview.innerText = 'Não informado';
            qPreview.style.color = 'var(--text-secondary)';
        }
    }
}

// ==================== CLIENTES E SERVIÇOS ====================

async function carregarClientes() {
    try {
        const res = await fetch('/api/clientes');
        const data = await res.json();
        if (data.sucesso) {
            state.clientes = data.dados;
            renderizarClientes(state.clientes);
        }
    } catch (e) {
        console.error('Erro ao carregar clientes:', e);
    }
}

function renderizarClientes(lista) {
    const tbody = document.getElementById('clientes-table-body');
    if (!tbody) return;
    tbody.innerHTML = '';
    
    if (lista.length === 0) {
        tbody.innerHTML = `<tr><td colspan="6" style="text-align: center; color: var(--text-secondary); padding: 24px;">Nenhum cliente cadastrado. Clique em "Novo Cliente" para começar.</td></tr>`;
        return;
    }

    lista.forEach(c => {
        const tr = document.createElement('tr');
        const badgeClass = c.tipo === 'MENSALISTA' ? 'badge-mensalista' : 'badge-avulso';
        tr.innerHTML = `
            <td><strong>${escapeHtml(c.nome)}</strong></td>
            <td><span class="badge ${badgeClass}">${c.tipo_label}</span></td>
            <td>${escapeHtml(c.telefone || '-')}</td>
            <td>${escapeHtml(c.email || '-')}</td>
            <td>${escapeHtml(c.observacoes || '-')}</td>
            <td style="text-align: right;">
                <button class="kebab-btn" title="Ações" onclick="abrirMenuCliente(event, ${c.id})">&#8942;</button>
            </td>
        `;
        tbody.appendChild(tr);
    });
}

function filtrarClientes(termo) {
    const t = termo.toLowerCase();
    const filtrados = state.clientes.filter(c => 
        c.nome.toLowerCase().includes(t) || 
        (c.telefone && c.telefone.includes(t))
    );
    renderizarClientes(filtrados);
}

async function carregarServicos() {
    try {
        const res = await fetch('/api/servicos');
        const data = await res.json();
        if (data.sucesso) {
            state.servicos = data.dados;
            renderizarServicos(state.servicos);
        }
    } catch (e) {
        console.error('Erro ao carregar serviços:', e);
    }
}

function renderizarServicos(lista) {
    const tbody = document.getElementById('servicos-table-body');
    if (!tbody) return;
    tbody.innerHTML = '';

    if (lista.length === 0) {
        tbody.innerHTML = `<tr><td colspan="4" style="text-align: center; color: var(--text-secondary); padding: 24px;">Nenhum serviço cadastrado na tabela de preços.</td></tr>`;
        return;
    }

    lista.forEach(s => {
        const tr = document.createElement('tr');
        tr.innerHTML = `
            <td><strong>${escapeHtml(s.nome)}</strong></td>
            <td><strong style="color: var(--accent-coffee); font-size: 14px;">${s.preco_formatado}</strong> / kg verde</td>
            <td>${escapeHtml(s.descricao || '-')}</td>
            <td style="text-align: right;">
                <button class="kebab-btn" title="Ações" onclick="abrirMenuServico(event, ${s.id})">&#8942;</button>
            </td>
        `;
        tbody.appendChild(tr);
    });
}

// Formulários
function initForms() {
    // Nova OS Form
    const ordemForm = document.getElementById('ordem-form');
    ordemForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        let clienteIdVal = parseInt(document.getElementById('ordem-cliente').value || '0');
        if (!clienteIdVal) {
            const textoBusca = normalizarTexto(document.getElementById('ordem-cliente-busca').value);
            const matchExato = state.clientes.find(c => normalizarTexto(c.nome) === textoBusca);
            if (matchExato) {
                clienteIdVal = matchExato.id;
            } else {
                alert('Selecione um cliente válido na lista de sugestões.');
                document.getElementById('ordem-cliente-busca').focus();
                return;
            }
        }
        const ptInput = (document.getElementById('ordem-peso-torrado')?.value || '').trim().replace(',', '.');
        const payload = {
            data_entrada: document.getElementById('ordem-data').value,
            cliente_id: clienteIdVal,
            tipo_servico_id: parseInt(document.getElementById('ordem-servico').value),
            peso_kg_verde: document.getElementById('ordem-peso').value.replace(',', '.'),
            desconto: document.getElementById('ordem-desconto').value.replace(',', '.') || '0.00',
            observacoes: document.getElementById('ordem-obs').value,
            peso_torrado_kg: ptInput !== '' ? ptInput : null
        };

        try {
            const res = await fetch('/api/ordens', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(payload)
            });
            const data = await res.json();
            if (data.sucesso) {
                fecharModal('modal-ordem');
                mostrarToast('Entrada de café registrada com sucesso!');
                carregarOrdensDoMes();
            } else {
                alert(data.erro || 'Erro ao registrar entrada');
            }
        } catch (err) {
            alert('Falha na comunicação com o servidor local.');
        }
    });

    // Cliente Form
    const clienteForm = document.getElementById('cliente-form');
    clienteForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        const id = document.getElementById('cliente-id').value;
        const payload = {
            nome: document.getElementById('cliente-nome').value,
            tipo: document.getElementById('cliente-tipo').value,
            telefone: document.getElementById('cliente-telefone').value,
            email: document.getElementById('cliente-email').value,
            observacoes: document.getElementById('cliente-obs').value
        };

        const url = id ? `/api/clientes/${id}` : '/api/clientes';
        const method = id ? 'PUT' : 'POST';

        try {
            const res = await fetch(url, {
                method,
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(payload)
            });
            const data = await res.json();
            if (data.sucesso) {
                fecharModal('modal-cliente');
                mostrarToast(id ? 'Cliente atualizado com sucesso!' : 'Cliente cadastrado!');
                carregarClientes();
            } else {
                alert(data.erro || 'Erro ao salvar cliente');
            }
        } catch (err) {
            alert('Falha na comunicação com o servidor local.');
        }
    });

    // Servico Form
    const servicoForm = document.getElementById('servico-form');
    servicoForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        const id = document.getElementById('servico-id').value;
        const payload = {
            nome: document.getElementById('servico-nome').value,
            preco_kg_verde: document.getElementById('servico-preco').value.replace(',', '.'),
            descricao: document.getElementById('servico-desc').value
        };

        const url = id ? `/api/servicos/${id}` : '/api/servicos';
        const method = id ? 'PUT' : 'POST';

        try {
            const res = await fetch(url, {
                method,
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(payload)
            });
            const data = await res.json();
            if (data.sucesso) {
                fecharModal('modal-servico');
                mostrarToast(id ? 'Preço atualizado com sucesso!' : 'Novo serviço adicionado!');
                carregarServicos();
            } else {
                alert(data.erro || 'Erro ao salvar serviço');
            }
        } catch (err) {
            alert('Falha na comunicação com o servidor local.');
        }
    });
    // Config Empresa Form
    const configForm = document.getElementById('config-empresa-form');
    if (configForm) {
        configForm.addEventListener('submit', async (e) => {
            e.preventDefault();
            const payload = {
                nome_empresa: document.getElementById('cfg-nome').value,
                endereco: document.getElementById('cfg-endereco').value,
                cnpj: document.getElementById('cfg-cnpj').value,
                telefone: document.getElementById('cfg-telefone').value,
                email: document.getElementById('cfg-email').value,
                chave_pix: document.getElementById('cfg-pix').value
            };
            try {
                const res = await fetch('/api/config/empresa', {
                    method: 'PUT',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify(payload)
                });
                const data = await res.json();
                if (data.sucesso) {
                    fecharModal('modal-config-empresa');
                    mostrarToast('Dados da nota e chave PIX atualizados!');
                } else {
                    alert(data.erro || 'Erro ao salvar configurações.');
                }
            } catch (err) {
                alert('Falha ao salvar configurações da empresa.');
            }
        });
    }

    // Rendimento de Torra Form
    const rendForm = document.getElementById('rendimento-form');
    if (rendForm) {
        const dtInput = document.getElementById('rend-data');
        if (dtInput) dtInput.value = new Date().toISOString().split('T')[0];

        rendForm.addEventListener('submit', async (e) => {
            e.preventDefault();
            const payload = {
                data_torra: document.getElementById('rend-data').value,
                cliente_id: document.getElementById('rend-cliente').value || null,
                lote_descricao: document.getElementById('rend-lote').value,
                peso_verde_kg: document.getElementById('rend-verde').value.replace(',', '.'),
                peso_torrado_kg: document.getElementById('rend-torrado').value.replace(',', '.'),
                observacoes: document.getElementById('rend-obs').value
            };
            try {
                const res = await fetch('/api/rendimentos', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify(payload)
                });
                const data = await res.json();
                if (data.sucesso) {
                    rendForm.reset();
                    document.getElementById('rend-data').value = new Date().toISOString().split('T')[0];
                    recalcularPreviaQuebra();
                    mostrarToast(`Rendimento registrado! Quebra: ${data.dados.quebra_percentual}%`);
                    carregarRendimentos();
                } else {
                    alert(data.erro || 'Erro ao registrar rendimento.');
                }
            } catch (err) {
                alert('Falha na comunicação com o servidor local.');
            }
        });
    }
}

// ==================== RELATÓRIOS GERENCIAIS (SPRINT 4) ====================

function preencherSelectClientesRelatorio() {
    const sel = document.getElementById('rel-cliente');
    if (!sel) return;
    const prev = sel.value;
    sel.innerHTML = '<option value="">Todos os Clientes (Ranking)</option>';
    state.clientes.forEach(c => {
        sel.innerHTML += `<option value="${c.id}">${escapeHtml(c.nome)}</option>`;
    });
    if (prev) sel.value = prev;
}

async function carregarTodosRelatorios() {
    await carregarRelatorioMensal();
    await carregarRelatorioClientes();
}

async function carregarRelatorioMensal() {
    const ano = document.getElementById('rel-ano')?.value || state.anoAtual;
    try {
        const res = await fetch(`/api/relatorios/mensal?ano=${ano}`);
        const data = await res.json();
        if (!data.sucesso) return;
        const { resumo, meses } = data.dados;

        document.getElementById('rel-tot-geral').innerText = resumo.total_geral_formatado;
        document.getElementById('rel-tot-pago').innerText = resumo.total_pago_formatado;
        document.getElementById('rel-tot-pendente').innerText = resumo.total_pendente_formatado;
        document.getElementById('rel-tot-kg').innerText = resumo.total_kg_formatado;

        const tbody = document.getElementById('rel-mensal-body');
        tbody.innerHTML = '';
        meses.forEach(m => {
            const tr = document.createElement('tr');
            tr.innerHTML = `
                <td><strong>${m.mes_nome}</strong></td>
                <td>${m.qtd_lotes}</td>
                <td>${m.peso_formatado}</td>
                <td style="color:#0288D1;"><strong>${m.valor_pago_formatado}</strong></td>
                <td style="color:#D32F2F;">${m.valor_pendente_formatado}</td>
                <td><strong>${m.valor_total_formatado}</strong></td>
                <td>
                    <div style="background:var(--bg-surface-alt);border-radius:4px;height:12px;width:100%;overflow:hidden;">
                        <div style="background:var(--accent-terracotta);height:100%;width:${m.pct_barra}%;"></div>
                    </div>
                </td>
            `;
            tbody.appendChild(tr);
        });
    } catch (e) {
        console.error('Erro ao carregar relatório mensal:', e);
    }
}

async function carregarRelatorioClientes() {
    const ano = document.getElementById('rel-ano')?.value || '';
    const mes = document.getElementById('rel-mes')?.value || '';
    const clienteId = document.getElementById('rel-cliente')?.value || '';

    let url = `/api/relatorios/clientes?ano=${ano}`;
    if (mes) url += `&mes=${mes}`;
    if (clienteId) url += `&cliente_id=${clienteId}`;

    try {
        const res = await fetch(url);
        const data = await res.json();
        if (!data.sucesso) return;
        const { ranking_clientes, por_servico, detalhes_cliente } = data.dados;

        // Chips de distribuição por tipo de serviço
        const chipsDiv = document.getElementById('rel-servicos-chips');
        chipsDiv.innerHTML = '';
        por_servico.forEach(s => {
            chipsDiv.innerHTML += `
                <div style="background:var(--accent-ochre-soft);border:1px solid var(--border-kraft);border-radius:6px;padding:8px 12px;font-size:12px;">
                    <strong>${escapeHtml(s.servico_nome)}</strong>: ${s.qtd_lotes} lotes • ${s.peso_formatado} • <strong style="color:var(--accent-terracotta);">${s.valor_formatado}</strong>
                </div>
            `;
        });

        const thead = document.getElementById('rel-clientes-head');
        const tbody = document.getElementById('rel-clientes-body');
        tbody.innerHTML = '';

        if (clienteId) {
            thead.innerHTML = `<tr><th>Data</th><th>Serviço</th><th>Café Verde</th><th>Valor</th><th>Status</th><th>OBS</th></tr>`;
            if (detalhes_cliente.length === 0) {
                tbody.innerHTML = '<tr><td colspan="6" style="text-align:center;padding:20px;color:var(--text-secondary);">Nenhum serviço no período selecionado.</td></tr>';
                return;
            }
            detalhes_cliente.forEach(d => {
                const tr = document.createElement('tr');
                tr.className = `row-status-${d.status}`;
                tr.innerHTML = `
                    <td><strong>${d.data_formatada}</strong></td>
                    <td>${escapeHtml(d.servico_nome)}</td>
                    <td>${d.peso_formatado}</td>
                    <td><strong>${d.valor_formatado}</strong></td>
                    <td><span class="status-pill pill-${d.status}">${d.status}</span></td>
                    <td>${escapeHtml(d.observacoes)}</td>
                `;
                tbody.appendChild(tr);
            });
        } else {
            thead.innerHTML = `<tr><th>Cliente</th><th>Modalidade</th><th>Lotes</th><th>Café Verde</th><th>Pago</th><th>Pendente</th><th>Total Faturado</th></tr>`;
            if (ranking_clientes.length === 0) {
                tbody.innerHTML = '<tr><td colspan="7" style="text-align:center;padding:20px;color:var(--text-secondary);">Nenhum movimento encontrado.</td></tr>';
                return;
            }
            ranking_clientes.forEach(c => {
                const tr = document.createElement('tr');
                tr.innerHTML = `
                    <td><strong>${escapeHtml(c.cliente_nome)}</strong></td>
                    <td><span class="badge ${c.cliente_tipo === 'MENSALISTA' ? 'badge-mensalista' : 'badge-avulso'}">${c.cliente_tipo}</span></td>
                    <td>${c.qtd_lotes}</td>
                    <td><strong>${c.peso_formatado}</strong></td>
                    <td style="color:#0288D1;">${c.valor_pago_formatado}</td>
                    <td style="color:#D32F2F;">${c.valor_pendente_formatado}</td>
                    <td><strong style="color:var(--accent-coffee);">${c.valor_total_formatado}</strong></td>
                `;
                tbody.appendChild(tr);
            });
        }
    } catch (e) {
        console.error('Erro ao carregar relatório por cliente:', e);
    }
}

function exportarRelatorioCSV() {
    const ano = document.getElementById('rel-ano')?.value || '';
    const mes = document.getElementById('rel-mes')?.value || '';
    const clienteId = document.getElementById('rel-cliente')?.value || '';
    let url = `/api/relatorios/clientes/csv?ano=${ano}`;
    if (mes) url += `&mes=${mes}`;
    if (clienteId) url += `&cliente_id=${clienteId}`;
    window.location.href = url;
}

// ==================== RENDIMENTO DE TORRA (SPRINT 4) ====================

function preencherSelectClientesRendimento() {
    const sel = document.getElementById('rend-cliente');
    if (!sel) return;
    const prev = sel.value;
    sel.innerHTML = '<option value="">Avulso / Controle Interno</option>';
    state.clientes.forEach(c => {
        sel.innerHTML += `<option value="${c.id}">${escapeHtml(c.nome)}</option>`;
    });
    if (prev) sel.value = prev;
}

function recalcularPreviaQuebra() {
    const pv = parseFloat((document.getElementById('rend-verde')?.value || '0').replace(',', '.')) || 0;
    const pt = parseFloat((document.getElementById('rend-torrado')?.value || '0').replace(',', '.')) || 0;
    if (pv > 0 && pt > 0 && pt <= pv) {
        const perda = pv - pt;
        const pct = (perda / pv) * 100;
        document.getElementById('rend-preview-perda').innerText = `-${perda.toLocaleString('pt-BR', { minimumFractionDigits: 2, maximumFractionDigits: 2 })} kg`;
        document.getElementById('rend-preview-pct').innerText = `${pct.toLocaleString('pt-BR', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}%`;
    } else {
        document.getElementById('rend-preview-perda').innerText = '0,00 kg';
        document.getElementById('rend-preview-pct').innerText = '0,00%';
    }
}

async function carregarRendimentos() {
    try {
        const res = await fetch('/api/rendimentos');
        const data = await res.json();
        if (!data.sucesso) return;
        document.getElementById('rend-media-quebra').innerText = data.dados.media_quebra_formatada;
        document.getElementById('rend-total-reg').innerText = data.dados.total_registros;

        const tbody = document.getElementById('rend-table-body');
        tbody.innerHTML = '';
        if (data.dados.itens.length === 0) {
            tbody.innerHTML = '<tr><td colspan="9" style="text-align:center;padding:24px;color:var(--text-secondary);">Nenhum registro de quebra cadastrado ainda.</td></tr>';
            return;
        }
        data.dados.itens.forEach(r => {
            const tr = document.createElement('tr');
            tr.innerHTML = `
                <td><strong>${r.data_formatada}</strong></td>
                <td>${escapeHtml(r.cliente_nome)}</td>
                <td>${escapeHtml(r.lote_descricao)}</td>
                <td>${r.peso_verde_formatado}</td>
                <td>${r.peso_torrado_formatado}</td>
                <td>-${r.perda_formatada}</td>
                <td><strong style="color:var(--accent-coffee);">${r.quebra_formatada}</strong></td>
                <td>${escapeHtml(r.observacoes)}</td>
                <td style="text-align:right;"><button class="kebab-btn" title="Ações" onclick="abrirMenuRendimento(event, ${r.id})">&#8942;</button></td>
            `;
            tbody.appendChild(tr);
        });
    } catch (e) {
        console.error('Erro ao carregar rendimentos:', e);
    }
}

async function excluirRendimento(id) {
    if (!confirm('Remover este registro de rendimento?')) return;
    const res = await fetch(`/api/rendimentos/${id}`, { method: 'DELETE' });
    const data = await res.json();
    if (data.sucesso) {
        mostrarToast('Registro de rendimento removido.');
        carregarRendimentos();
    }
}

// ==================== BACKUP E RESTAURAÇÃO (SPRINT 4) ====================

async function carregarBackups() {
    try {
        const res = await fetch('/api/backups');
        const data = await res.json();
        if (!data.sucesso) return;
        const tbody = document.getElementById('backup-table-body');
        tbody.innerHTML = '';
        if (data.dados.length === 0) {
            tbody.innerHTML = '<tr><td colspan="4" style="text-align:center;padding:24px;color:var(--text-secondary);">Nenhum backup gerado ainda. Clique em "Fazer Backup Agora".</td></tr>';
            return;
        }
        data.dados.forEach(b => {
            const tr = document.createElement('tr');
            tr.innerHTML = `
                <td><strong>${escapeHtml(b.arquivo)}</strong></td>
                <td>${b.criado_em}</td>
                <td>${b.tamanho_kb} KB</td>
                <td style="text-align:right;">
                    <button class="kebab-btn" title="Ações" onclick="abrirMenuBackup(event, '${escapeHtml(b.arquivo)}')">&#8942;</button>
                </td>
            `;
            tbody.appendChild(tr);
        });
    } catch (e) {
        console.error('Erro ao listar backups:', e);
    }
}

async function criarBackupAgora() {
    try {
        const res = await fetch('/api/backups', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: '{}'
        });
        const data = await res.json();
        if (data.sucesso) {
            mostrarToast(`Backup salvo: ${data.dados.arquivo} (${data.dados.tamanho_kb} KB)`);
            carregarBackups();
        } else {
            alert(data.erro || 'Erro ao gerar backup.');
        }
    } catch (e) {
        alert(`Falha ao criar backup: ${e.message || e}`);
    }
}

async function carregarAuditoria() {
    const tbody = document.getElementById('audit-table-body');
    if (!tbody) return;
    try {
        const res = await fetch('/api/auditoria');
        const data = await res.json();
        if (!data.sucesso) return;
        tbody.innerHTML = '';
        if (data.dados.length === 0) {
            tbody.innerHTML = '<tr><td colspan="5" style="text-align:center;padding:20px;color:var(--text-secondary);">Nenhum evento de estorno registrado.</td></tr>';
            return;
        }
        data.dados.forEach(ev => {
            const tr = document.createElement('tr');
            const dt = (ev.criado_em || '').replace('T', ' ').slice(0, 19);
            tr.innerHTML = `
                <td>${escapeHtml(dt)}</td>
                <td><strong>${escapeHtml(ev.entidade)}</strong></td>
                <td>#${ev.entidade_id}</td>
                <td><span class="badge" style="background:#FFEBEE;color:#C62828;">${escapeHtml(ev.acao)}</span></td>
                <td>${escapeHtml(ev.motivo || '-')}</td>
            `;
            tbody.appendChild(tr);
        });
    } catch (e) {
        console.error('Erro ao carregar auditoria:', e);
    }
}

async function restaurarBackup(arquivo) {
    if (!confirm(`ATENÇÃO: Restaurar o banco para "${arquivo}"?\n\nUma cópia preventiva automática do estado atual será criada antes da restauração.`)) {
        return;
    }
    try {
        const res = await fetch('/api/backups/restaurar', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ arquivo })
        });
        const data = await res.json();
        if (data.sucesso) {
            alert(data.dados.mensagem);
            carregarClientes();
            carregarServicos();
            carregarOrdensDoMes();
            carregarBackups();
        } else {
            alert(data.erro || 'Erro ao restaurar backup.');
        }
    } catch (e) {
        alert('Falha ao restaurar backup.');
    }
}

// ==================== FATURAMENTO & EMISSÃO DE NOTAS ====================

function preencherSelectClientesFaturamento() {
    const sel = document.getElementById('fat-cliente');
    if (!sel) return;
    const valorAnterior = sel.value;
    sel.innerHTML = '<option value="">Selecione o Cliente...</option>';
    state.clientes.forEach(c => {
        sel.innerHTML += `<option value="${c.id}">${escapeHtml(c.nome)} (${c.tipo_label})</option>`;
    });
    if (valorAnterior) sel.value = valorAnterior;
}

async function carregarPendentesFaturamento() {
    const clienteId = document.getElementById('fat-cliente')?.value;
    const mes = document.getElementById('fat-mes')?.value;
    const tbody = document.getElementById('fat-pendentes-body');
    if (!tbody) return;

    if (!clienteId) {
        state.pendentesFaturamento = [];
        tbody.innerHTML = '<tr><td colspan="8" style="text-align: center; color: var(--text-secondary); padding: 28px;">Selecione um cliente acima para listar os serviços em aberto para faturamento.</td></tr>';
        recalcularResumoFatura();
        return;
    }

    let url = `/api/faturamento/pendentes?cliente_id=${clienteId}&ano=${state.anoAtual}`;
    if (mes) url += `&mes=${mes}`;

    try {
        const res = await fetch(url);
        const data = await res.json();
        if (data.sucesso) {
            state.pendentesFaturamento = data.dados;
            renderizarPendentesFaturamento();
        }
    } catch (e) {
        console.error('Erro ao carregar pendentes:', e);
    }
}

function renderizarPendentesFaturamento() {
    const tbody = document.getElementById('fat-pendentes-body');
    tbody.innerHTML = '';

    if (state.pendentesFaturamento.length === 0) {
        tbody.innerHTML = '<tr><td colspan="8" style="text-align: center; color: var(--text-secondary); padding: 28px;">Nenhum serviço em aberto encontrado para este cliente/período.</td></tr>';
        recalcularResumoFatura();
        return;
    }

    state.pendentesFaturamento.forEach(item => {
        const tr = document.createElement('tr');
        tr.className = `row-status-${item.status}`;
        // DT-06: Não pré-marcar ordens já vinculadas a uma fatura em aberto
        const checked = (item.status === 'FEITO' && !item.ja_faturada) ? 'checked' : '';
        const badgeFat = item.ja_faturada
            ? ` <span class="badge" style="background:#FFF3E0;color:#E65100;margin-left:4px;">Já em Nota</span>`
            : '';
        tr.innerHTML = `
            <td style="text-align: center;">
                <input type="checkbox" class="fat-check-item" data-id="${item.id}" data-kg="${item.peso_kg_verde}" data-total="${item.valor_total}" ${checked} onchange="recalcularResumoFatura()">
            </td>
            <td><strong>${item.data_entrada_formatada}</strong></td>
            <td>${escapeHtml(item.servico_nome)}${badgeFat}</td>
            <td><strong>${item.peso_formatado}</strong></td>
            <td>${item.preco_unitario_formatado}</td>
            <td><strong>${item.valor_total_formatado}</strong></td>
            <td><span class="status-pill pill-${item.status}">${item.status === 'FEITO' ? 'Feito' : 'Para Fazer'}</span></td>
            <td><span style="font-size: 12px; color: var(--text-secondary);">${escapeHtml(item.observacoes || '-')}</span></td>
        `;
        tbody.appendChild(tr);
    });
    recalcularResumoFatura();
}

function selecionarTodosPendentes(marcar) {
    document.querySelectorAll('.fat-check-item').forEach(cb => { cb.checked = marcar; });
    recalcularResumoFatura();
}

function recalcularResumoFatura() {
    let qtd = 0;
    let totalKg = 0;
    let subtotal = 0;

    document.querySelectorAll('.fat-check-item:checked').forEach(cb => {
        qtd += 1;
        totalKg += parseFloat(cb.getAttribute('data-kg')) || 0;
        subtotal += parseFloat(cb.getAttribute('data-total')) || 0;
    });

    const descInput = (document.getElementById('fat-desconto-extra')?.value || '0').replace(',', '.');
    const descontoExtra = parseFloat(descInput) || 0;
    const liquido = Math.max(0, subtotal - descontoExtra);

    const elQtd = document.getElementById('fat-resumo-qtd');
    const elKg = document.getElementById('fat-resumo-kg');
    const elTot = document.getElementById('fat-resumo-total');
    if (elQtd) elQtd.innerText = `${qtd} lote${qtd === 1 ? '' : 's'}`;
    if (elKg) elKg.innerText = `${totalKg.toLocaleString('pt-BR', { minimumFractionDigits: 2, maximumFractionDigits: 2 })} kg`;
    if (elTot) elTot.innerText = `R$ ${liquido.toLocaleString('pt-BR', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
}

async function emitirFaturaSelecionada(marcarPago) {
    const clienteId = parseInt(document.getElementById('fat-cliente')?.value || '0');
    if (!clienteId) {
        alert('Selecione um cliente primeiro.');
        return;
    }

    const ordemIds = [];
    document.querySelectorAll('.fat-check-item:checked').forEach(cb => {
        ordemIds.push(parseInt(cb.getAttribute('data-id')));
    });

    if (ordemIds.length === 0) {
        alert('Selecione pelo menos um serviço na tabela para gerar a nota.');
        return;
    }

    if (marcarPago && !confirm(`Confirmar emissão da nota e dar baixa em lote (${ordemIds.length} serviço(s)) como PAGO?`)) {
        return;
    }

    const mesVal = document.getElementById('fat-mes')?.value;
    const payload = {
        cliente_id: clienteId,
        ordem_ids: ordemIds,
        desconto_extra: (document.getElementById('fat-desconto-extra')?.value || '0').replace(',', '.'),
        referencia_mes: mesVal ? parseInt(mesVal) : null,
        referencia_ano: state.anoAtual,
        observacoes: document.getElementById('fat-obs')?.value || '',
        marcar_pago: marcarPago
    };

    try {
        const res = await fetch('/api/faturas', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });
        const data = await res.json();
        if (data.sucesso) {
            mostrarToast(`Nota ${data.dados.numero_nota} gerada com sucesso!`);
            window.open(`/nota/${data.dados.id}`, '_blank');
            carregarPendentesFaturamento();
            carregarHistoricoFaturas();
            carregarOrdensDoMes();
        } else {
            alert(data.erro || 'Erro ao gerar nota.');
        }
    } catch (e) {
        alert('Falha na comunicação com o servidor local.');
    }
}

async function emitirNotaAvulsa(ordemId, clienteId) {
    try {
        const res = await fetch('/api/faturas', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                cliente_id: clienteId,
                ordem_ids: [ordemId],
                desconto_extra: '0.00',
                referencia_mes: state.mesAtual,
                referencia_ano: state.anoAtual,
                marcar_pago: false
            })
        });
        const data = await res.json();
        if (data.sucesso) {
            mostrarToast(`Nota avulsa ${data.dados.numero_nota} gerada!`);
            window.open(`/nota/${data.dados.id}`, '_blank');
        } else {
            alert(data.erro || 'Erro ao emitir nota avulsa.');
        }
    } catch (e) {
        alert('Falha ao emitir nota avulsa.');
    }
}

async function carregarHistoricoFaturas() {
    const tbody = document.getElementById('fat-historico-body');
    if (!tbody) return;
    try {
        const res = await fetch('/api/faturas');
        const data = await res.json();
        if (data.sucesso) {
            state.faturas = data.dados;
            renderizarHistoricoFaturas();
        }
    } catch (e) {
        console.error('Erro ao carregar histórico de faturas:', e);
    }
}

function renderizarHistoricoFaturas() {
    const tbody = document.getElementById('fat-historico-body');
    tbody.innerHTML = '';

    if (state.faturas.length === 0) {
        tbody.innerHTML = '<tr><td colspan="9" style="text-align: center; color: var(--text-secondary); padding: 24px;">Nenhuma nota emitida ainda.</td></tr>';
        return;
    }

    state.faturas.forEach(f => {
        const tr = document.createElement('tr');
        const isPaga = f.status === 'PAGA';
        const pillClass = isPaga ? 'pill-PAGO' : 'pill-FEITO';
        const btnPagar = isPaga
            ? ''
            : `<button class="btn btn-primary" style="padding: 4px 8px; font-size: 11px; margin-left: 4px;" onclick="confirmarPagamentoFatura(${f.id})">✅ Baixar Lote</button>`;

        tr.innerHTML = `
            <td><strong>${escapeHtml(f.numero_nota)}</strong></td>
            <td>${f.data_emissao_formatada}</td>
            <td><strong>${escapeHtml(f.cliente_nome)}</strong></td>
            <td>${escapeHtml(f.referencia_texto)}</td>
            <td>${f.qtd_itens}</td>
            <td>${f.peso_total_formatado}</td>
            <td><strong>${f.valor_liquido_formatado}</strong></td>
            <td><span class="status-pill ${pillClass}">${isPaga ? 'PAGA' : 'EM ABERTO'}</span></td>
            <td style="text-align: right;">
                <button class="kebab-btn" title="Ações" onclick="abrirMenuFatura(event, ${f.id}, '${escapeHtml(f.numero_nota)}', ${isPaga})">&#8942;</button>
            </td>
        `;
        tbody.appendChild(tr);
    });
}

async function confirmarPagamentoFatura(faturaId) {
    if (!confirm('Confirmar recebimento desta nota e marcar todos os seus serviços como PAGO em lote?')) return;
    try {
        const res = await fetch(`/api/faturas/${faturaId}/pagar`, { method: 'PUT' });
        const data = await res.json();
        if (data.sucesso) {
            mostrarToast('Pagamento confirmado e todos os serviços marcados como PAGO!');
            carregarHistoricoFaturas();
            carregarPendentesFaturamento();
            carregarOrdensDoMes();
        } else {
            alert(data.erro || 'Erro ao baixar fatura.');
        }
    } catch (e) {
        alert('Erro de comunicação ao confirmar pagamento.');
    }
}

async function abrirModalConfigEmpresa() {
    try {
        const res = await fetch('/api/config/empresa');
        const data = await res.json();
        if (data.sucesso) {
            const cfg = data.dados;
            document.getElementById('cfg-nome').value = cfg.nome_empresa || '';
            document.getElementById('cfg-endereco').value = cfg.endereco || '';
            document.getElementById('cfg-cnpj').value = cfg.cnpj || '';
            document.getElementById('cfg-telefone').value = cfg.telefone || '';
            document.getElementById('cfg-email').value = cfg.email || '';
            document.getElementById('cfg-pix').value = cfg.chave_pix || '';
            document.getElementById('modal-config-empresa').style.display = 'flex';
        }
    } catch (e) {
        alert('Erro ao carregar dados da empresa.');
    }
}

function abrirModalCliente() {
    document.getElementById('cliente-form').reset();
    document.getElementById('cliente-id').value = '';
    document.getElementById('modal-cliente-title').innerText = 'Novo Cliente';
    document.getElementById('modal-cliente').style.display = 'flex';
}

function editarCliente(id) {
    const c = state.clientes.find(item => item.id === id);
    if (!c) return;
    document.getElementById('cliente-id').value = c.id;
    document.getElementById('cliente-nome').value = c.nome;
    document.getElementById('cliente-tipo').value = c.tipo;
    document.getElementById('cliente-telefone').value = c.telefone || '';
    document.getElementById('cliente-email').value = c.email || '';
    document.getElementById('cliente-obs').value = c.observacoes || '';
    document.getElementById('modal-cliente-title').innerText = 'Editar Cliente';
    document.getElementById('modal-cliente').style.display = 'flex';
}

function abrirModalServico() {
    document.getElementById('servico-form').reset();
    document.getElementById('servico-id').value = '';
    document.getElementById('modal-servico-title').innerText = 'Novo Serviço na Tabela';
    document.getElementById('modal-servico').style.display = 'flex';
}

function editarServico(id) {
    const s = state.servicos.find(item => item.id === id);
    if (!s) return;
    document.getElementById('servico-id').value = s.id;
    document.getElementById('servico-nome').value = s.nome;
    document.getElementById('servico-preco').value = s.preco_kg_verde;
    document.getElementById('servico-desc').value = s.descricao || '';
    document.getElementById('modal-servico-title').innerText = 'Alterar Preço do Serviço';
    document.getElementById('modal-servico').style.display = 'flex';
}

function fecharModal(modalId) {
    document.getElementById(modalId).style.display = 'none';
}

function mostrarToast(msg) {
    const t = document.getElementById('toast');
    t.innerText = msg;
    t.style.display = 'block';
    setTimeout(() => { t.style.display = 'none'; }, 3000);
}

function escapeHtml(text) {
    if (!text) return '';
    const map = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#039;' };
    return String(text).replace(/[&<>"']/g, m => map[m]);
}

function normalizarTexto(texto) {
    return String(texto || '')
        .normalize('NFD')
        .replace(/[\u0300-\u036f]/g, '')
        .toLowerCase()
        .trim();
}

// ==================== EXCLUSÃO DE NOTA / FATURA ====================

async function excluirFatura(faturaId, numeroNota) {
    const motivo = prompt(`Informe o motivo do estorno da nota ${numeroNota}:\n(As ordens vinculadas voltarão a ficar livres para novo faturamento)`, 'Revisão de cobrança');
    if (motivo === null) return;
    try {
        const res = await fetch(`/api/faturas/${faturaId}?motivo=${encodeURIComponent(motivo)}`, { method: 'DELETE' });
        const data = await res.json();
        if (data.sucesso) {
            mostrarToast(`Nota ${numeroNota} estornada e registrada na auditoria!`);
            carregarHistoricoFaturas();
            carregarPendentesFaturamento();
            carregarOrdensDoMes();
        } else {
            alert(data.erro || 'Erro ao estornar nota.');
        }
    } catch (e) {
        alert('Falha de comunicação ao estornar nota.');
    }
}

// ==================== MENU DE 3 PONTINHOS (⋮) ====================

let _kebabBtnAtual = null;

function initKebabMenuGlobal() {
    document.addEventListener('click', (e) => {
        const portal = document.getElementById('kebab-menu-portal');
        if (!portal || portal.style.display === 'none') return;
        if (!portal.contains(e.target) && !e.target.closest('.kebab-btn')) {
            fecharMenuAcoes();
        }
    });
    document.addEventListener('keydown', (e) => {
        if (e.key === 'Escape') fecharMenuAcoes();
    });
    window.addEventListener('scroll', fecharMenuAcoes, true);
    window.addEventListener('resize', fecharMenuAcoes);
}

function fecharMenuAcoes() {
    const portal = document.getElementById('kebab-menu-portal');
    if (portal) portal.style.display = 'none';
    if (_kebabBtnAtual) {
        _kebabBtnAtual.classList.remove('open');
        _kebabBtnAtual = null;
    }
}

function abrirMenuAcoes(event, itens) {
    event.stopPropagation();
    const btn = event.currentTarget;
    const portal = document.getElementById('kebab-menu-portal');
    if (!portal) return;

    if (_kebabBtnAtual === btn && portal.style.display === 'block') {
        fecharMenuAcoes();
        return;
    }

    fecharMenuAcoes();
    _kebabBtnAtual = btn;
    btn.classList.add('open');

    portal.innerHTML = '';
    itens.forEach(item => {
        if (item.divider) {
            const div = document.createElement('div');
            div.className = 'kebab-menu-divider';
            portal.appendChild(div);
            return;
        }
        const el = document.createElement('button');
        el.type = 'button';
        el.className = `kebab-menu-item${item.danger ? ' danger' : ''}`;
        el.innerHTML = `<span>${item.icon || ''}</span><span>${escapeHtml(item.label)}</span>`;
        el.onclick = () => {
            fecharMenuAcoes();
            item.onClick();
        };
        portal.appendChild(el);
    });

    portal.style.display = 'block';
    const rect = btn.getBoundingClientRect();
    const menuRect = portal.getBoundingClientRect();

    let left = rect.right - menuRect.width;
    if (left < 10) left = 10;

    let top = rect.bottom + 4;
    if (top + menuRect.height > window.innerHeight - 10) {
        top = Math.max(10, rect.top - menuRect.height - 4);
    }

    portal.style.left = `${left}px`;
    portal.style.top = `${top}px`;
}

function abrirMenuOrdem(event, ordemId, clienteId, statusAtual) {
    abrirMenuAcoes(event, [
        { icon: '📄', label: 'Emitir Nota Avulsa (PDF)', onClick: () => emitirNotaAvulsa(ordemId, clienteId) },
        { icon: '🔥', label: 'Informar Rendimento (Pós-Torra)', onClick: () => informarRendimentoOrdem(ordemId) },
        { icon: '🔄', label: 'Avançar Status', onClick: () => ciclarStatus(ordemId, statusAtual) },
        { divider: true },
        { icon: '🗑️', label: 'Excluir Serviço', danger: true, onClick: () => excluirOrdem(ordemId) }
    ]);
}

async function informarRendimentoOrdem(ordemId) {
    const ordem = state.ordens.find(o => o.id === ordemId);
    const atual = ordem?.peso_torrado_kg ? String(ordem.peso_torrado_kg).replace('.', ',') : '';
    const entrada = prompt(
        `Informe o peso PÓS-TORRA em kg para exibir o rendimento na nota (café verde: ${ordem?.peso_formatado || ''}).\nDeixe em branco para limpar:`,
        atual
    );
    if (entrada === null) return;
    const limpo = entrada.trim().replace(',', '.');
    try {
        const res = await fetch(`/api/ordens/${ordemId}/rendimento`, {
            method: 'PUT',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ peso_torrado_kg: limpo !== '' ? limpo : null })
        });
        const data = await res.json();
        if (data.sucesso) {
            mostrarToast(data.dados.quebra_percentual
                ? `Rendimento salvo! Quebra: ${data.dados.quebra_percentual}`
                : 'Rendimento removido da ordem.');
            carregarOrdensDoMes();
        } else {
            alert(data.erro || 'Erro ao atualizar rendimento.');
        }
    } catch (e) {
        alert('Falha na comunicação com o servidor local.');
    }
}

function abrirMenuFatura(event, faturaId, numeroNota, isPaga) {
    const itens = [
        { icon: '📄', label: 'Abrir / Salvar PDF', onClick: () => window.open(`/nota/${faturaId}`, '_blank') }
    ];
    if (!isPaga) {
        itens.push({ icon: '✅', label: 'Confirmar Pagamento (Lote)', onClick: () => confirmarPagamentoFatura(faturaId) });
    }
    itens.push({ divider: true });
    itens.push({ icon: '🗑️', label: 'Excluir Nota', danger: true, onClick: () => excluirFatura(faturaId, numeroNota) });
    abrirMenuAcoes(event, itens);
}

function abrirMenuCliente(event, clienteId) {
    abrirMenuAcoes(event, [
        { icon: '✏️', label: 'Editar Cliente', onClick: () => editarCliente(clienteId) }
    ]);
}

function abrirMenuServico(event, servicoId) {
    abrirMenuAcoes(event, [
        { icon: '💲', label: 'Alterar Preço / Editar', onClick: () => editarServico(servicoId) }
    ]);
}

function abrirMenuRendimento(event, regId) {
    abrirMenuAcoes(event, [
        { icon: '🗑️', label: 'Excluir Registro', danger: true, onClick: () => excluirRendimento(regId) }
    ]);
}

function abrirMenuBackup(event, arquivo) {
    abrirMenuAcoes(event, [
        { icon: '⬇️', label: 'Baixar Arquivo .db', onClick: () => { window.location.href = `/api/backups/download/${encodeURIComponent(arquivo)}`; } },
        { divider: true },
        { icon: '♻️', label: 'Restaurar este Backup', danger: true, onClick: () => restaurarBackup(arquivo) }
    ]);
}

// ==================== AUTOCOMPLETE INTELIGENTE DE CLIENTE (NOVA OS) ====================

let _autoIndex = -1;
let _autoFiltrados = [];

function initClienteAutocomplete() {
    const input = document.getElementById('ordem-cliente-busca');
    const hidden = document.getElementById('ordem-cliente');
    const lista = document.getElementById('ordem-cliente-sugestoes');
    if (!input || !hidden || !lista) return;

    input.addEventListener('input', () => {
        hidden.value = '';
        renderizarSugestoesCliente(input.value);
    });

    input.addEventListener('focus', () => {
        renderizarSugestoesCliente(input.value);
    });

    input.addEventListener('keydown', (e) => {
        if (lista.style.display !== 'block') return;
        if (e.key === 'ArrowDown') {
            e.preventDefault();
            if (_autoFiltrados.length > 0) {
                _autoIndex = (_autoIndex + 1) % _autoFiltrados.length;
                destacarSugestaoAtiva();
            }
        } else if (e.key === 'ArrowUp') {
            e.preventDefault();
            if (_autoFiltrados.length > 0) {
                _autoIndex = (_autoIndex - 1 + _autoFiltrados.length) % _autoFiltrados.length;
                destacarSugestaoAtiva();
            }
        } else if (e.key === 'Enter' && _autoIndex >= 0 && _autoFiltrados[_autoIndex]) {
            e.preventDefault();
            selecionarClienteAutocomplete(_autoFiltrados[_autoIndex]);
        } else if (e.key === 'Escape') {
            fecharSugestoesCliente();
        }
    });

    document.addEventListener('click', (e) => {
        if (!e.target.closest('.autocomplete-wrapper')) {
            fecharSugestoesCliente();
        }
    });
}

function renderizarSugestoesCliente(termoRaw) {
    const lista = document.getElementById('ordem-cliente-sugestoes');
    if (!lista) return;
    const termo = normalizarTexto(termoRaw);

    let filtrados = state.clientes;
    if (termo) {
        const comeca = [];
        const contem = [];
        state.clientes.forEach(c => {
            const norm = normalizarTexto(c.nome);
            if (norm.startsWith(termo)) comeca.push(c);
            else if (norm.includes(termo)) contem.push(c);
        });
        filtrados = [...comeca, ...contem];
    }

    _autoFiltrados = filtrados.slice(0, 12);
    _autoIndex = _autoFiltrados.length > 0 ? 0 : -1;
    lista.innerHTML = '';

    if (_autoFiltrados.length === 0) {
        lista.innerHTML = '<div class="autocomplete-empty">Nenhum cliente encontrado.</div>';
    } else {
        _autoFiltrados.forEach((c, idx) => {
            const div = document.createElement('div');
            div.className = `autocomplete-item${idx === _autoIndex ? ' active' : ''}`;
            const badgeClass = c.tipo === 'MENSALISTA' ? 'badge-mensalista' : 'badge-avulso';
            div.innerHTML = `
                <span><strong>${escapeHtml(c.nome)}</strong></span>
                <span class="badge ${badgeClass}">${c.tipo === 'MENSALISTA' ? 'Mensalista' : 'Avulso'}</span>
            `;
            div.onmousedown = (e) => {
                e.preventDefault();
                selecionarClienteAutocomplete(c);
            };
            lista.appendChild(div);
        });
    }
    lista.style.display = 'block';
}

function destacarSugestaoAtiva() {
    const itens = document.querySelectorAll('#ordem-cliente-sugestoes .autocomplete-item');
    itens.forEach((el, idx) => {
        el.classList.toggle('active', idx === _autoIndex);
        if (idx === _autoIndex) el.scrollIntoView({ block: 'nearest' });
    });
}

function selecionarClienteAutocomplete(cliente) {
    document.getElementById('ordem-cliente-busca').value = cliente.nome;
    document.getElementById('ordem-cliente').value = cliente.id;
    fecharSugestoesCliente();
}

function fecharSugestoesCliente() {
    const lista = document.getElementById('ordem-cliente-sugestoes');
    if (lista) lista.style.display = 'none';
    _autoIndex = -1;
}
