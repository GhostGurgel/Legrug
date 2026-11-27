// Estado da Aplicação
const state = {
    currentTab: 'clientes',
    clientes: [],
    servicos: []
};

// Inicialização
document.addEventListener('DOMContentLoaded', () => {
    initNavigation();
    carregarClientes();
    carregarServicos();
    initForms();
});

// Navegação entre Abas
function initNavigation() {
    const navItems = document.querySelectorAll('.nav-item');
    navItems.forEach(item => {
        item.addEventListener('click', () => {
            const tab = item.getAttribute('data-tab');
            if (tab === 'ordens') {
                mostrarToast('Módulo de Ordens de Serviço previsto para a Sprint 2.');
                return;
            }
            if (tab === 'faturamento' || tab === 'relatorios') {
                mostrarToast('Módulo em desenvolvimento nas próximas sprints.');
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

// Clientes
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

// Serviços e Tabela de Preços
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

// Formulários e Modais
function initForms() {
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
