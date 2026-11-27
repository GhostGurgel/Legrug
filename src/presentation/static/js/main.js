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
    servicos: []
};

// Inicialização
document.addEventListener('DOMContentLoaded', () => {
    initNavigation();
    initMonthBar();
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
            if (tab === 'faturamento' || tab === 'relatorios') {
                mostrarToast('Módulo em desenvolvimento nas Sprints 3 e 4.');
                return;
            }
            navItems.forEach(i => i.classList.remove('active'));
            item.classList.add('active');
            
            document.querySelectorAll('.tab-view').forEach(view => view.style.display = 'none');
            const targetView = document.getElementById(`tab-${tab}`);
            if (targetView) targetView.style.display = 'block';
            state.currentTab = tab;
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
        
        tr.innerHTML = `
            <td><strong>${o.data_entrada_formatada}</strong></td>
            <td><strong>${escapeHtml(o.cliente_nome)}</strong></td>
            <td>${escapeHtml(o.servico_nome)}</td>
            <td><strong style="color: var(--accent-coffee); font-size: 14px;">${o.peso_formatado}</strong></td>
            <td><strong>${o.valor_total_formatado}</strong></td>
            <td>
                <span class="status-pill ${pillClass}" title="Clique para avançar status" onclick="ciclarStatus(${o.id}, '${o.status}')">
                    ● ${o.status_label} ↻
                </span>
            </td>
            <td><span style="font-size: 12px; color: var(--text-secondary);">${escapeHtml(o.observacoes || '-')}</span></td>
            <td style="text-align: right;">
                <button class="btn btn-danger" style="padding: 4px 8px; font-size: 11px;" onclick="excluirOrdem(${o.id})">Excluir</button>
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
    if (!confirm('Deseja realmente excluir este registro de serviço?')) return;
    try {
        const res = await fetch(`/api/ordens/${ordemId}`, { method: 'DELETE' });
        const data = await res.json();
        if (data.sucesso) {
            mostrarToast('Registro de serviço removido!');
            carregarOrdensDoMes();
        }
    } catch (e) {
        alert('Erro ao excluir ordem.');
    }
}

// Modal Nova Entrada
function abrirModalNovaOrdem() {
    const form = document.getElementById('ordem-form');
    form.reset();
    document.getElementById('ordem-data').value = new Date().toISOString().split('T')[0];
    
    // Preencher select de clientes
    const selCliente = document.getElementById('ordem-cliente');
    selCliente.innerHTML = '<option value="">Selecione o Cliente...</option>';
    state.clientes.forEach(c => {
        selCliente.innerHTML += `<option value="${c.id}">${escapeHtml(c.nome)} (${c.tipo_label})</option>`;
    });

    // Preencher select de serviços
    const selServico = document.getElementById('ordem-servico');
    selServico.innerHTML = '<option value="">Selecione o Serviço...</option>';
    state.servicos.forEach(s => {
        selServico.innerHTML += `<option value="${s.id}" data-preco="${s.preco_kg_verde}">${escapeHtml(s.nome)} — ${s.preco_formatado}/kg</option>`;
    });

    recalcularPreviaOS();
    document.getElementById('modal-ordem').style.display = 'flex';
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
                <button class="btn btn-secondary" style="padding: 4px 8px; font-size: 11px;" onclick="editarCliente(${c.id})">Editar</button>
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
                <button class="btn btn-secondary" style="padding: 4px 8px; font-size: 11px;" onclick="editarServico(${s.id})">Alterar Preço</button>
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
        const payload = {
            data_entrada: document.getElementById('ordem-data').value,
            cliente_id: parseInt(document.getElementById('ordem-cliente').value),
            tipo_servico_id: parseInt(document.getElementById('ordem-servico').value),
            peso_kg_verde: document.getElementById('ordem-peso').value.replace(',', '.'),
            desconto: document.getElementById('ordem-desconto').value.replace(',', '.') || '0.00',
            observacoes: document.getElementById('ordem-obs').value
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
