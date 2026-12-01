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
    anosDisponiveis: [new Date().getFullYear()],
    ordens: [],
    clientes: [],
    servicos: [],
    pendentesFaturamento: [],
    faturas: [],
    sortOrdensCampo: 'data',
    sortOrdensDir: 'desc'
};

function obterDataLocalISO(dataObj = new Date()) {
    const y = dataObj.getFullYear();
    const m = String(dataObj.getMonth() + 1).padStart(2, '0');
    const d = String(dataObj.getDate()).padStart(2, '0');
    return `${y}-${m}-${d}`;
}

function obterDataPadraoParaNovaOS() {
    const hoje = new Date();
    if (state.anoAtual === hoje.getFullYear() && state.mesAtual === (hoje.getMonth() + 1)) {
        return obterDataLocalISO(hoje);
    }
    const m = String(state.mesAtual).padStart(2, '0');
    return `${state.anoAtual}-${m}-01`;
}

// Inicialização
document.addEventListener('DOMContentLoaded', async () => {
    initNavigation();
    initMonthBar();
    initKebabMenuGlobal();
    initClienteAutocomplete();
    initFatClienteAutocomplete();
    await carregarAnosDisponiveis();
    carregarClientes();
    carregarServicos();
    carregarOrdensDoMes();
    carregarPerfilEmpresa();
    initForms();
    setTimeout(verificarAtualizacaoSilenciosa, 2000);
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

// Barra de Meses (Estilo Planilha) + Gestão de Anos
function initMonthBar() {
    const bar = document.getElementById('month-bar');
    atualizarSeletoresDeAno();

    MESES.forEach(m => {
        const btn = document.createElement('button');
        btn.className = `month-tab ${m.num === state.mesAtual ? 'active' : ''}`;
        btn.setAttribute('data-mes', String(m.num));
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

async function carregarAnosDisponiveis() {
    try {
        const res = await fetch('/api/sistema/anos');
        const data = await res.json();
        if (data.sucesso && Array.isArray(data.dados.anos) && data.dados.anos.length > 0) {
            state.anosDisponiveis = data.dados.anos;
            if (!state.anosDisponiveis.includes(state.anoAtual)) {
                state.anoAtual = data.dados.ano_atual || state.anosDisponiveis[state.anosDisponiveis.length - 1];
            }
        }
    } catch (e) {
        console.error('Erro ao carregar anos disponíveis:', e);
    }
    atualizarSeletoresDeAno();
}

function atualizarSeletoresDeAno() {
    const anos = [...new Set([...state.anosDisponiveis, state.anoAtual])].sort((a, b) => a - b);
    const anosDesc = [...anos].reverse();

    ['ordens-ano', 'fat-ano', 'rel-ano'].forEach(id => {
        const sel = document.getElementById(id);
        if (!sel) return;
        const atual = parseInt(sel.value || '0') || state.anoAtual;
        sel.innerHTML = '';
        anosDesc.forEach(ano => {
            const opt = document.createElement('option');
            opt.value = String(ano);
            opt.textContent = String(ano);
            sel.appendChild(opt);
        });
        sel.value = anos.includes(atual) ? String(atual) : String(state.anoAtual);
    });
}

function alterarAnoSelecionado(novoAnoVal) {
    const ano = parseInt(novoAnoVal);
    if (!ano) return;
    state.anoAtual = ano;
    const fatAno = document.getElementById('fat-ano');
    const relAno = document.getElementById('rel-ano');
    if (fatAno) fatAno.value = String(ano);
    if (relAno) relAno.value = String(ano);
    carregarOrdensDoMes();
}

async function criarNovoAno() {
    const proximoSugerido = Math.max(...state.anosDisponiveis, state.anoAtual) + 1;
    const entrada = prompt('Qual ano deseja criar no Legrug?', String(proximoSugerido));
    if (entrada === null) return;
    const anoNum = parseInt(entrada.trim(), 10);
    if (isNaN(anoNum) || anoNum < 2020 || anoNum > 2100) {
        alert('Informe um ano válido entre 2020 e 2100.');
        return;
    }

    try {
        const res = await fetch('/api/sistema/anos', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ ano: anoNum })
        });
        const data = await res.json();
        if (!data.sucesso) {
            alert(data.erro || 'Não foi possível criar o novo ano.');
            return;
        }
        state.anosDisponiveis = data.dados.anos;
        state.anoAtual = data.dados.ano_criado;
        state.mesAtual = 1; // Abre em Janeiro do novo ano
        atualizarSeletoresDeAno();

        const ordAno = document.getElementById('ordens-ano');
        const fatAno = document.getElementById('fat-ano');
        const relAno = document.getElementById('rel-ano');
        if (ordAno) ordAno.value = String(state.anoAtual);
        if (fatAno) fatAno.value = String(state.anoAtual);
        if (relAno) relAno.value = String(state.anoAtual);

        document.querySelectorAll('.month-tab').forEach(b => {
            b.classList.toggle('active', b.getAttribute('data-mes') === '1');
        });
        mostrarToast(`Ano ${state.anoAtual} criado e selecionado!`);
        carregarOrdensDoMes();
    } catch (e) {
        alert('Falha ao criar novo ano.');
    }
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
        tbody.innerHTML = `<tr><td colspan="9" style="text-align: center; color: var(--text-secondary); padding: 32px;">Nenhum serviço registrado neste mês. Clique em "+ Nova Entrada de Café" para adicionar.</td></tr>`;
        atualizarBarraLoteOrdens();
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
            <td style="text-align: center;">
                <input type="checkbox" class="ordem-check-item" data-id="${o.id}" onchange="atualizarBarraLoteOrdens()">
            </td>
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
    const checkAll = document.getElementById('ordens-check-all');
    if (checkAll) checkAll.checked = false;
    atualizarBarraLoteOrdens();
}

function selecionarTodasOrdens(marcar) {
    document.querySelectorAll('.ordem-check-item').forEach(cb => { cb.checked = marcar; });
    atualizarBarraLoteOrdens();
}

function atualizarBarraLoteOrdens() {
    const selecionados = document.querySelectorAll('.ordem-check-item:checked').length;
    const btn = document.getElementById('btn-excluir-lote-ordens');
    const countEl = document.getElementById('ordens-sel-count');
    if (countEl) countEl.textContent = String(selecionados);
    if (btn) btn.style.display = selecionados > 0 ? 'inline-flex' : 'none';
}

async function excluirOrdensSelecionadas() {
    const ids = [];
    document.querySelectorAll('.ordem-check-item:checked').forEach(cb => {
        ids.push(parseInt(cb.getAttribute('data-id')));
    });
    if (ids.length === 0) return;

    const motivo = prompt(
        `Confirma o estorno de ${ids.length} serviço(s) selecionado(s)?\n(O histórico será preservado na auditoria)\n\nMotivo:`,
        'Estorno em lote'
    );
    if (motivo === null) return;

    try {
        const res = await fetch('/api/ordens/estornar-lote', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ ordem_ids: ids, motivo: motivo.trim() || 'Estorno em lote' })
        });
        const data = await res.json();
        if (data.sucesso) {
            mostrarToast(`${data.dados.estornadas} serviço(s) estornado(s) com sucesso!`);
            carregarOrdensDoMes();
        } else {
            alert(data.erro || 'Erro ao estornar serviços selecionados.');
        }
    } catch (e) {
        alert('Falha ao estornar serviços em lote.');
    }
}

function filtrarOrdens() {
    const statusFiltro = document.getElementById('filtro-status').value;
    const busca = document.getElementById('filtro-busca').value.toLowerCase().trim();

    let filtradas = [...state.ordens];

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

    const dir = state.sortOrdensDir === 'asc' ? 1 : -1;
    const statusOrdem = { PARA_FAZER: 1, FEITO: 2, PAGO: 3 };
    filtradas.sort((a, b) => {
        let cmp = 0;
        if (state.sortOrdensCampo === 'cliente') {
            cmp = (a.cliente_nome || '').localeCompare(b.cliente_nome || '', 'pt-BR', { sensitivity: 'base' });
        } else if (state.sortOrdensCampo === 'servico') {
            cmp = (a.servico_nome || '').localeCompare(b.servico_nome || '', 'pt-BR', { sensitivity: 'base' });
        } else if (state.sortOrdensCampo === 'status') {
            cmp = (statusOrdem[a.status] || 99) - (statusOrdem[b.status] || 99);
        } else {
            cmp = (a.data_entrada || '').localeCompare(b.data_entrada || '');
        }
        if (cmp === 0) {
            cmp = (a.id || 0) - (b.id || 0);
        }
        return cmp * dir;
    });

    atualizarIndicadoresOrdenacao();
    renderizarOrdens(filtradas);
}

function ordenarOrdensPor(campo) {
    if (state.sortOrdensCampo === campo) {
        state.sortOrdensDir = state.sortOrdensDir === 'asc' ? 'desc' : 'asc';
    } else {
        state.sortOrdensCampo = campo;
        state.sortOrdensDir = campo === 'data' ? 'desc' : 'asc';
    }
    const sel = document.getElementById('filtro-ordem');
    if (sel) sel.value = `${state.sortOrdensCampo}_${state.sortOrdensDir}`;
    filtrarOrdens();
}

function alterarOrdenacaoSelect() {
    const sel = document.getElementById('filtro-ordem');
    if (!sel) return;
    const [campo, dir] = sel.value.split('_');
    state.sortOrdensCampo = campo || 'data';
    state.sortOrdensDir = dir || 'desc';
    filtrarOrdens();
}

function atualizarIndicadoresOrdenacao() {
    ['data', 'cliente', 'servico', 'status'].forEach(campo => {
        const el = document.getElementById(`sort-ind-${campo}`);
        if (!el) return;
        if (state.sortOrdensCampo === campo) {
            el.textContent = state.sortOrdensDir === 'asc' ? '▲' : '▼';
            el.classList.add('active');
        } else {
            el.textContent = '⇅';
            el.classList.remove('active');
        }
    });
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

// Modal Nova / Editar Entrada
function _preencherSelectServicosModal(servicoSelecionadoId = null, precoCongeladoAtual = null) {
    const selServico = document.getElementById('ordem-servico');
    selServico.innerHTML = '<option value="">Selecione o Serviço...</option>';
    let encontrou = false;
    state.servicos.forEach(s => {
        const isAtual = servicoSelecionadoId !== null && String(s.id) === String(servicoSelecionadoId);
        if (isAtual) encontrou = true;
        const precoOpt = (isAtual && precoCongeladoAtual !== null) ? precoCongeladoAtual : s.preco_kg_verde;
        selServico.innerHTML += `<option value="${s.id}" data-preco="${precoOpt}">${escapeHtml(s.nome)} — R$ ${parseFloat(precoOpt).toLocaleString('pt-BR', {minimumFractionDigits: 2})}/kg</option>`;
    });
    if (servicoSelecionadoId !== null && !encontrou && precoCongeladoAtual !== null) {
        selServico.innerHTML += `<option value="${servicoSelecionadoId}" data-preco="${precoCongeladoAtual}">Serviço da OS — R$ ${parseFloat(precoCongeladoAtual).toLocaleString('pt-BR', {minimumFractionDigits: 2})}/kg</option>`;
    }
    if (servicoSelecionadoId !== null) selServico.value = String(servicoSelecionadoId);
}

function abrirModalNovaOrdem() {
    const form = document.getElementById('ordem-form');
    form.reset();
    document.getElementById('ordem-id').value = '';
    document.getElementById('modal-ordem-title').innerText = 'Nova Entrada de Café';
    document.getElementById('ordem-submit-btn').innerText = 'Registrar Entrada';
    document.getElementById('ordem-data').value = obterDataPadraoParaNovaOS();

    // Limpar busca inteligente de cliente
    const buscaCli = document.getElementById('ordem-cliente-busca');
    const hiddenCli = document.getElementById('ordem-cliente');
    if (buscaCli) buscaCli.value = '';
    if (hiddenCli) hiddenCli.value = '';
    fecharSugestoesCliente();

    _preencherSelectServicosModal();
    recalcularPreviaOS();
    document.getElementById('modal-ordem').style.display = 'flex';
    setTimeout(() => buscaCli?.focus(), 60);
}

function editarOrdem(ordemId) {
    const o = state.ordens.find(item => item.id === ordemId);
    if (!o) return;
    const form = document.getElementById('ordem-form');
    form.reset();

    document.getElementById('ordem-id').value = o.id;
    document.getElementById('modal-ordem-title').innerText = `Editar Ordem #${o.id}`;
    document.getElementById('ordem-submit-btn').innerText = 'Salvar Alterações';
    document.getElementById('ordem-data').value = o.data_entrada;
    document.getElementById('ordem-cliente').value = o.cliente_id;
    document.getElementById('ordem-cliente-busca').value = o.cliente_nome;
    fecharSugestoesCliente();

    _preencherSelectServicosModal(o.tipo_servico_id, o.preco_unitario);
    document.getElementById('ordem-peso').value = String(o.peso_kg_verde).replace('.', ',');

    const bruto = parseFloat(o.valor_bruto) || 0;
    const descReais = parseFloat(o.desconto) || 0;
    const descPct = bruto > 0 && descReais > 0 ? ((descReais / bruto) * 100) : 0;
    document.getElementById('ordem-desconto').value = descPct > 0 ? descPct.toFixed(2).replace('.', ',') : '';
    document.getElementById('ordem-obs').value = o.observacoes || '';

    recalcularPreviaOS();
    document.getElementById('modal-ordem').style.display = 'flex';
}

function recalcularPreviaOS() {
    const selServico = document.getElementById('ordem-servico');
    const opt = selServico.options[selServico.selectedIndex];
    const precoUnitario = opt ? parseFloat(opt.getAttribute('data-preco') || 0) : 0;
    
    const pesoInput = document.getElementById('ordem-peso').value.replace(',', '.');
    const peso = parseFloat(pesoInput) || 0;

    const descPctInput = document.getElementById('ordem-desconto').value.replace(',', '.');
    const descPct = Math.min(100, Math.max(0, parseFloat(descPctInput) || 0));

    const bruto = peso * precoUnitario;
    const descontoValor = bruto * (descPct / 100);
    const total = Math.max(0, bruto - descontoValor);

    if (precoUnitario > 0 && peso > 0) {
        const descInfo = descPct > 0
            ? `(- ${descPct.toLocaleString('pt-BR', {maximumFractionDigits: 2})}% = R$ ${descontoValor.toLocaleString('pt-BR', {minimumFractionDigits: 2, maximumFractionDigits: 2})})`
            : '';
        document.getElementById('calc-preview-detalhe').innerText = `${peso.toLocaleString('pt-BR', {minimumFractionDigits: 2})} kg × R$ ${precoUnitario.toLocaleString('pt-BR', {minimumFractionDigits: 2})}/kg ${descInfo}`;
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
            const nomeDigitado = document.getElementById('ordem-cliente-busca').value.trim();
            const textoBusca = normalizarTexto(nomeDigitado);
            const matchExato = state.clientes.find(c => normalizarTexto(c.nome) === textoBusca);
            if (matchExato) {
                clienteIdVal = matchExato.id;
            } else if (nomeDigitado.length >= 2) {
                if (!confirm(`O cliente "${nomeDigitado}" ainda não está cadastrado.\nDeseja cadastrá-lo agora (apenas o nome) e registrar o serviço?`)) {
                    document.getElementById('ordem-cliente-busca').focus();
                    return;
                }
                const novoCli = await criarClienteRapidoNaOS(nomeDigitado, true);
                if (!novoCli) return;
                clienteIdVal = novoCli.id;
            } else {
                alert('Informe ou selecione um cliente válido.');
                document.getElementById('ordem-cliente-busca').focus();
                return;
            }
        }
        const ordemId = document.getElementById('ordem-id')?.value || '';
        const descPctStr = (document.getElementById('ordem-desconto').value || '0').trim().replace(',', '.') || '0';
        const payload = {
            data_entrada: document.getElementById('ordem-data').value,
            cliente_id: clienteIdVal,
            tipo_servico_id: parseInt(document.getElementById('ordem-servico').value),
            peso_kg_verde: document.getElementById('ordem-peso').value.replace(',', '.'),
            desconto_percentual: descPctStr,
            observacoes: document.getElementById('ordem-obs').value
        };

        const url = ordemId ? `/api/ordens/${ordemId}` : '/api/ordens';
        const method = ordemId ? 'PUT' : 'POST';

        try {
            const res = await fetch(url, {
                method,
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(payload)
            });
            const data = await res.json();
            if (data.sucesso) {
                fecharModal('modal-ordem');
                mostrarToast(ordemId ? 'Ordem de serviço atualizada com sucesso!' : 'Entrada de café registrada com sucesso!');
                carregarOrdensDoMes();
            } else {
                alert(data.erro || 'Erro ao salvar ordem de serviço');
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
    // Config Empresa Form (Perfil da Torrefação + Logo + PIX)
    const configForm = document.getElementById('config-empresa-form');
    if (configForm) {
        configForm.addEventListener('submit', async (e) => {
            e.preventDefault();
            const payload = {
                nome_empresa: document.getElementById('cfg-nome').value,
                slogan: document.getElementById('cfg-slogan')?.value || '',
                endereco: document.getElementById('cfg-endereco').value,
                cnpj: document.getElementById('cfg-cnpj').value,
                telefone: document.getElementById('cfg-telefone').value,
                email: document.getElementById('cfg-email').value,
                responsavel: document.getElementById('cfg-responsavel')?.value || '',
                chave_pix: document.getElementById('cfg-pix').value
            };
            try {
                if (state.logoPendenteBase64) {
                    const resLogo = await fetch('/api/config/logo', {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({ imagem_base64: state.logoPendenteBase64 })
                    });
                    const dataLogo = await resLogo.json();
                    if (!dataLogo.sucesso) {
                        alert(dataLogo.erro || 'Erro ao salvar imagem da logo.');
                        return;
                    }
                    state.logoPendenteBase64 = null;
                }
                if (state.assinaturaPendenteBase64) {
                    const resAss = await fetch('/api/config/assinatura', {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({ imagem_base64: state.assinaturaPendenteBase64 })
                    });
                    const dataAss = await resAss.json();
                    if (!dataAss.sucesso) {
                        alert(dataAss.erro || 'Erro ao salvar imagem da assinatura.');
                        return;
                    }
                    state.assinaturaPendenteBase64 = null;
                }
                const res = await fetch('/api/config/empresa', {
                    method: 'PUT',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify(payload)
                });
                const data = await res.json();
                if (data.sucesso) {
                    aplicarPerfilNaSidebar(data.dados, true);
                    fecharModal('modal-config-empresa');
                    mostrarToast('Perfil da torrefação atualizado! As próximas notas já usarão estes dados.');
                } else {
                    alert(data.erro || 'Erro ao salvar configurações.');
                }
            } catch (err) {
                alert('Falha ao salvar perfil da torrefação.');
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
    const hidden = document.getElementById('fat-cliente');
    const busca = document.getElementById('fat-cliente-busca');
    if (!hidden || !busca) return;
    if (hidden.value) {
        const cli = state.clientes.find(c => String(c.id) === String(hidden.value));
        if (cli) {
            busca.value = cli.nome;
        } else {
            hidden.value = '';
            busca.value = '';
        }
    }
}

async function carregarPendentesFaturamento() {
    const clienteId = document.getElementById('fat-cliente')?.value;
    const mes = document.getElementById('fat-mes')?.value;
    const tbody = document.getElementById('fat-pendentes-body');
    if (!tbody) return;

    if (!clienteId) {
        state.pendentesFaturamento = [];
        tbody.innerHTML = '<tr><td colspan="9" style="text-align: center; color: var(--text-secondary); padding: 28px;">Selecione um cliente acima para listar os serviços em aberto para faturamento.</td></tr>';
        recalcularResumoFatura();
        return;
    }

    const anoFat = parseInt(document.getElementById('fat-ano')?.value || '') || state.anoAtual;
    let url = `/api/faturamento/pendentes?cliente_id=${clienteId}&ano=${anoFat}`;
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
        tbody.innerHTML = '<tr><td colspan="9" style="text-align: center; color: var(--text-secondary); padding: 28px;">Nenhum serviço em aberto encontrado para este cliente/período.</td></tr>';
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

        let rendCell = '<span style="font-size:11px;color:var(--text-secondary);">Aguardando torra</span>';
        if (item.status === 'FEITO') {
            const valAtual = item.peso_torrado_kg ? String(item.peso_torrado_kg).replace('.', ',') : '';
            const verdeNum = parseFloat(item.peso_kg_verde) || 0;
            const torradoNum = parseFloat(item.peso_torrado_kg) || 0;
            const quebraTxt = (verdeNum > 0 && torradoNum > 0 && torradoNum <= verdeNum)
                ? `Quebra: ${(((verdeNum - torradoNum) / verdeNum) * 100).toFixed(2).replace('.', ',')}%`
                : 'Opcional';
            rendCell = `
                <div style="display:flex;flex-direction:column;gap:3px;">
                    <input type="text" class="form-input fat-peso-torrado" data-id="${item.id}" data-verde="${item.peso_kg_verde}" value="${valAtual}" placeholder="kg torrado" style="padding:4px 7px;font-size:12px;width:110px;" oninput="atualizarQuebraPendente(this)">
                    <span class="fat-quebra-label" id="fat-quebra-${item.id}" style="font-size:11px;font-weight:700;color:var(--accent-terracotta);">${quebraTxt}</span>
                </div>
            `;
        }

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
            <td>${rendCell}</td>
            <td><span style="font-size: 12px; color: var(--text-secondary);">${escapeHtml(item.observacoes || '-')}</span></td>
        `;
        tbody.appendChild(tr);
    });
    recalcularResumoFatura();
}

function atualizarQuebraPendente(inputEl) {
    const id = inputEl.getAttribute('data-id');
    const verde = parseFloat(inputEl.getAttribute('data-verde')) || 0;
    const raw = (inputEl.value || '').trim().replace(',', '.');
    const lbl = document.getElementById(`fat-quebra-${id}`);
    if (!lbl) return;
    if (!raw) {
        lbl.innerText = 'Opcional';
        lbl.style.color = 'var(--text-secondary)';
        return;
    }
    const torrado = parseFloat(raw);
    if (verde > 0 && torrado > 0 && torrado <= verde) {
        const pct = (((verde - torrado) / verde) * 100).toFixed(2).replace('.', ',');
        lbl.innerText = `Quebra: ${pct}%`;
        lbl.style.color = 'var(--accent-terracotta)';
    } else {
        lbl.innerText = 'Valor deve ser ≤ verde';
        lbl.style.color = '#B71C1C';
    }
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

    const descPctInput = (document.getElementById('fat-desconto-extra')?.value || '0').replace(',', '.');
    const descPct = Math.min(100, Math.max(0, parseFloat(descPctInput) || 0));
    const descontoExtra = subtotal * (descPct / 100);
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

    // Salvar rendimentos pós-torra opcionais preenchidos na montagem da nota
    for (const oid of ordemIds) {
        const inputPt = document.querySelector(`.fat-peso-torrado[data-id="${oid}"]`);
        if (inputPt) {
            const valLimpo = (inputPt.value || '').trim().replace(',', '.');
            const resRend = await fetch(`/api/ordens/${oid}/rendimento`, {
                method: 'PUT',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ peso_torrado_kg: valLimpo !== '' ? valLimpo : null })
            });
            const dataRend = await resRend.json();
            if (!dataRend.sucesso) {
                alert(`Erro no peso pós-torra do serviço #${oid}: ${dataRend.erro}`);
                return;
            }
        }
    }

    let subtotalSelecionado = 0;
    document.querySelectorAll('.fat-check-item:checked').forEach(cb => {
        subtotalSelecionado += parseFloat(cb.getAttribute('data-total')) || 0;
    });
    const descPctRaw = (document.getElementById('fat-desconto-extra')?.value || '0').replace(',', '.');
    const descPctVal = Math.min(100, Math.max(0, parseFloat(descPctRaw) || 0));
    const descontoExtraReais = (subtotalSelecionado * (descPctVal / 100)).toFixed(2);

    const mesVal = document.getElementById('fat-mes')?.value;
    const anoFat = parseInt(document.getElementById('fat-ano')?.value || '') || state.anoAtual;
    const payload = {
        cliente_id: clienteId,
        ordem_ids: ordemIds,
        desconto_extra: descontoExtraReais,
        referencia_mes: mesVal ? parseInt(mesVal) : null,
        referencia_ano: anoFat,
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

async function carregarPerfilEmpresa() {
    try {
        const res = await fetch('/api/config/empresa');
        const data = await res.json();
        if (data.sucesso) {
            aplicarPerfilNaSidebar(data.dados, false);
        }
    } catch (e) {
        console.error('Erro ao carregar perfil da torrefação:', e);
    }
}

function aplicarPerfilNaSidebar(cfg, atualizarLogoCache) {
    if (!cfg) return;
    const titleEl = document.getElementById('sidebar-brand-title');
    const tagEl = document.getElementById('sidebar-brand-tagline');
    if (titleEl && cfg.nome_empresa) {
        titleEl.textContent = cfg.nome_empresa.split('—')[0].trim();
    }
    if (tagEl && cfg.slogan) {
        tagEl.textContent = cfg.slogan;
    }
    if (atualizarLogoCache) {
        const ts = Date.now();
        const imgSidebar = document.getElementById('sidebar-logo-img');
        const imgPreview = document.getElementById('cfg-logo-preview');
        if (imgSidebar) imgSidebar.src = `/api/config/logo?v=${ts}`;
        if (imgPreview) imgPreview.src = `/api/config/logo?v=${ts}`;
    }
}

function previewLogoPerfil(event) {
    const file = event.target.files?.[0];
    if (!file) return;
    if (file.size > 2 * 1024 * 1024) {
        alert('A imagem deve ter no máximo 2 MB.');
        event.target.value = '';
        return;
    }
    const reader = new FileReader();
    reader.onload = () => {
        state.logoPendenteBase64 = reader.result;
        const preview = document.getElementById('cfg-logo-preview');
        if (preview) preview.src = reader.result;
    };
    reader.readAsDataURL(file);
}

async function restaurarLogoPadrao() {
    try {
        const res = await fetch('/api/config/logo', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ restaurar_padrao: true })
        });
        const data = await res.json();
        if (data.sucesso) {
            state.logoPendenteBase64 = null;
            const input = document.getElementById('cfg-logo-input');
            if (input) input.value = '';
            aplicarPerfilNaSidebar({}, true);
            mostrarToast('Logo restaurada para o padrão.');
        }
    } catch (e) {
        alert('Erro ao restaurar logo padrão.');
    }
}

function previewAssinaturaPerfil(event) {
    const file = event.target.files?.[0];
    if (!file) return;
    if (file.size > 2 * 1024 * 1024) {
        alert('A imagem da assinatura deve ter no máximo 2 MB.');
        event.target.value = '';
        return;
    }
    const reader = new FileReader();
    reader.onload = () => {
        state.assinaturaPendenteBase64 = reader.result;
        const preview = document.getElementById('cfg-assinatura-preview');
        const vazio = document.getElementById('cfg-assinatura-vazio');
        if (preview) {
            preview.src = reader.result;
            preview.style.display = 'block';
        }
        if (vazio) vazio.style.display = 'none';
    };
    reader.readAsDataURL(file);
}

async function removerAssinaturaPerfil() {
    try {
        const res = await fetch('/api/config/assinatura', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ remover: true })
        });
        const data = await res.json();
        if (data.sucesso) {
            state.assinaturaPendenteBase64 = null;
            const input = document.getElementById('cfg-assinatura-input');
            if (input) input.value = '';
            const preview = document.getElementById('cfg-assinatura-preview');
            const vazio = document.getElementById('cfg-assinatura-vazio');
            if (preview) { preview.src = ''; preview.style.display = 'none'; }
            if (vazio) vazio.style.display = 'inline';
            mostrarToast('Assinatura removida do perfil.');
        }
    } catch (e) {
        alert('Erro ao remover assinatura.');
    }
}

async function abrirModalConfigEmpresa() {
    try {
        const res = await fetch('/api/config/empresa');
        const data = await res.json();
        if (data.sucesso) {
            const cfg = data.dados;
            state.logoPendenteBase64 = null;
            state.assinaturaPendenteBase64 = null;
            const inputLogo = document.getElementById('cfg-logo-input');
            if (inputLogo) inputLogo.value = '';
            const inputAss = document.getElementById('cfg-assinatura-input');
            if (inputAss) inputAss.value = '';
            const preview = document.getElementById('cfg-logo-preview');
            if (preview) preview.src = `/api/config/logo?v=${Date.now()}`;

            const assPreview = document.getElementById('cfg-assinatura-preview');
            const assVazio = document.getElementById('cfg-assinatura-vazio');
            if (assPreview && assVazio) {
                assPreview.onload = () => { assPreview.style.display = 'block'; assVazio.style.display = 'none'; };
                assPreview.onerror = () => { assPreview.style.display = 'none'; assVazio.style.display = 'inline'; };
                assPreview.src = `/api/config/assinatura?v=${Date.now()}`;
            }

            document.getElementById('cfg-nome').value = cfg.nome_empresa || '';
            if (document.getElementById('cfg-slogan')) document.getElementById('cfg-slogan').value = cfg.slogan || '';
            document.getElementById('cfg-endereco').value = cfg.endereco || '';
            document.getElementById('cfg-cnpj').value = cfg.cnpj || '';
            document.getElementById('cfg-telefone').value = cfg.telefone || '';
            document.getElementById('cfg-email').value = cfg.email || '';
            if (document.getElementById('cfg-responsavel')) document.getElementById('cfg-responsavel').value = cfg.responsavel || '';
            document.getElementById('cfg-pix').value = cfg.chave_pix || '';
            document.getElementById('modal-config-empresa').style.display = 'flex';
        }
    } catch (e) {
        alert('Erro ao carregar perfil da torrefação.');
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
    const itens = [
        { icon: '✏️', label: 'Editar Serviço', onClick: () => editarOrdem(ordemId) },
        { icon: '📄', label: 'Emitir Nota Avulsa (PDF)', onClick: () => emitirNotaAvulsa(ordemId, clienteId) },
        { icon: '🔄', label: 'Avançar Status', onClick: () => ciclarStatus(ordemId, statusAtual) }
    ];
    if (statusAtual !== 'PARA_FAZER') {
        itens.push({ icon: '🔥', label: 'Informar Rendimento (Pós-Torra)', onClick: () => informarRendimentoOrdem(ordemId) });
    }
    itens.push({ divider: true });
    itens.push({ icon: '🗑️', label: 'Excluir Serviço', danger: true, onClick: () => excluirOrdem(ordemId) });
    abrirMenuAcoes(event, itens);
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
    } else {
        itens.push({ icon: '↩️', label: 'Reverter para Em Aberto', onClick: () => reverterPagamentoFatura(faturaId, numeroNota) });
    }
    itens.push({ divider: true });
    itens.push({ icon: '🗑️', label: 'Excluir Nota', danger: true, onClick: () => excluirFatura(faturaId, numeroNota) });
    abrirMenuAcoes(event, itens);
}

async function reverterPagamentoFatura(faturaId, numeroNota) {
    if (!confirm(`Reverter a nota ${numeroNota} de PAGA para EM ABERTO?\n\nTodos os serviços vinculados voltarão para o status FEITO.`)) return;
    try {
        const res = await fetch(`/api/faturas/${faturaId}/reverter-pagamento`, {
            method: 'PUT',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ motivo: `Reversão manual da nota ${numeroNota}` })
        });
        const data = await res.json();
        if (data.sucesso) {
            mostrarToast(`Nota ${numeroNota} revertida para EM ABERTO e serviços devolvidos para FEITO!`);
            carregarHistoricoFaturas();
            carregarPendentesFaturamento();
            carregarOrdensDoMes();
        } else {
            alert(data.erro || 'Erro ao reverter pagamento da nota.');
        }
    } catch (e) {
        alert('Erro de comunicação ao reverter pagamento da nota.');
    }
}

function abrirMenuCliente(event, clienteId) {
    abrirMenuAcoes(event, [
        { icon: '✏️', label: 'Editar Cliente', onClick: () => editarCliente(clienteId) },
        { divider: true },
        { icon: '🗑️', label: 'Excluir Cliente', danger: true, onClick: () => excluirCliente(clienteId) }
    ]);
}

async function excluirCliente(clienteId) {
    const cli = state.clientes.find(c => c.id === clienteId);
    const nome = cli ? cli.nome : `#${clienteId}`;
    if (!confirm(`Remover o cliente "${nome}" da lista ativa?\n(O histórico de ordens e notas anteriores será preservado.)`)) return;
    try {
        const res = await fetch(`/api/clientes/${clienteId}`, { method: 'DELETE' });
        const data = await res.json();
        if (data.sucesso) {
            mostrarToast(`Cliente "${nome}" removido.`);
            carregarClientes();
        } else {
            alert(data.erro || 'Não foi possível remover o cliente.');
        }
    } catch (e) {
        alert('Erro de comunicação ao remover cliente.');
    }
}

function abrirMenuServico(event, servicoId) {
    abrirMenuAcoes(event, [
        { icon: '💲', label: 'Alterar Preço / Editar', onClick: () => editarServico(servicoId) },
        { divider: true },
        { icon: '🗑️', label: 'Excluir Serviço', danger: true, onClick: () => excluirServico(servicoId) }
    ]);
}

async function excluirServico(servicoId) {
    const srv = state.servicos.find(s => s.id === servicoId);
    const nome = srv ? srv.nome : `#${servicoId}`;
    if (!confirm(`Remover o serviço "${nome}" da tabela de preços?\n(Ordens históricas já lançadas serão preservadas.)`)) return;
    try {
        const res = await fetch(`/api/servicos/${servicoId}`, { method: 'DELETE' });
        const data = await res.json();
        if (data.sucesso) {
            mostrarToast(`Serviço "${nome}" removido da tabela de preços.`);
            carregarServicos();
        } else {
            alert(data.erro || 'Não foi possível remover o serviço.');
        }
    } catch (e) {
        alert('Erro de comunicação ao remover serviço.');
    }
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

    const nomeLimpo = (termoRaw || '').trim();
    const temMatchExato = Boolean(
        termo && state.clientes.some(c => normalizarTexto(c.nome) === termo)
    );

    _autoFiltrados = filtrados.slice(0, 12);
    _autoIndex = _autoFiltrados.length > 0 ? 0 : -1;
    lista.innerHTML = '';

    if (_autoFiltrados.length === 0 && !nomeLimpo) {
        lista.innerHTML = '<div class="autocomplete-empty">Digite para buscar ou cadastrar um novo cliente.</div>';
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

        if (nomeLimpo.length >= 2 && !temMatchExato) {
            const criarDiv = document.createElement('div');
            criarDiv.className = 'autocomplete-item';
            criarDiv.style.background = 'var(--accent-ochre-soft)';
            criarDiv.style.color = 'var(--accent-terracotta)';
            criarDiv.innerHTML = `
                <span><strong>➕ Registrar novo cliente "${escapeHtml(nomeLimpo)}"</strong></span>
                <span class="badge badge-avulso">Cadastro Rápido</span>
            `;
            criarDiv.onmousedown = (e) => {
                e.preventDefault();
                criarClienteRapidoNaOS(nomeLimpo, false);
            };
            lista.appendChild(criarDiv);
        }
    }
    lista.style.display = 'block';
}

async function criarClienteRapidoNaOS(nomeCliente, silencioso = false) {
    const nome = (nomeCliente || '').trim();
    if (nome.length < 2) {
        alert('Informe pelo menos 2 caracteres para o nome do cliente.');
        return null;
    }
    try {
        const res = await fetch('/api/clientes', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ nome, tipo: 'AVULSO' })
        });
        const data = await res.json();
        if (!data.sucesso) {
            alert(data.erro || 'Não foi possível cadastrar o cliente.');
            return null;
        }
        const novoCliente = data.dados;
        await carregarClientes();
        selecionarClienteAutocomplete(novoCliente);
        if (!silencioso) {
            mostrarToast(`Cliente "${novoCliente.nome}" cadastrado! Demais dados podem ser completados depois na aba Clientes.`);
        }
        return novoCliente;
    } catch (e) {
        alert('Falha ao cadastrar cliente rápido.');
        return null;
    }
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

// ==================== AUTOCOMPLETE DE CLIENTE (FATURAMENTO & NOTAS) ====================

let _fatAutoIndex = -1;
let _fatAutoFiltrados = [];

function initFatClienteAutocomplete() {
    const input = document.getElementById('fat-cliente-busca');
    const hidden = document.getElementById('fat-cliente');
    const lista = document.getElementById('fat-cliente-sugestoes');
    if (!input || !hidden || !lista) return;

    input.addEventListener('input', () => {
        const tinhaValor = hidden.value !== '';
        hidden.value = '';
        if (tinhaValor || input.value.trim() === '') {
            carregarPendentesFaturamento();
        }
        renderizarSugestoesFatCliente(input.value);
    });

    input.addEventListener('focus', () => {
        renderizarSugestoesFatCliente(input.value);
    });

    input.addEventListener('keydown', (e) => {
        if (lista.style.display !== 'block') return;
        if (e.key === 'ArrowDown') {
            e.preventDefault();
            if (_fatAutoFiltrados.length > 0) {
                _fatAutoIndex = (_fatAutoIndex + 1) % _fatAutoFiltrados.length;
                destacarSugestaoFatAtiva();
            }
        } else if (e.key === 'ArrowUp') {
            e.preventDefault();
            if (_fatAutoFiltrados.length > 0) {
                _fatAutoIndex = (_fatAutoIndex - 1 + _fatAutoFiltrados.length) % _fatAutoFiltrados.length;
                destacarSugestaoFatAtiva();
            }
        } else if (e.key === 'Enter' && _fatAutoIndex >= 0 && _fatAutoFiltrados[_fatAutoIndex]) {
            e.preventDefault();
            selecionarFatClienteAutocomplete(_fatAutoFiltrados[_fatAutoIndex]);
        } else if (e.key === 'Escape') {
            fecharSugestoesFatCliente();
        }
    });

    document.addEventListener('click', (e) => {
        if (!e.target.closest('.autocomplete-wrapper')) {
            fecharSugestoesFatCliente();
        }
    });
}

function renderizarSugestoesFatCliente(termoRaw) {
    const lista = document.getElementById('fat-cliente-sugestoes');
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

    _fatAutoFiltrados = filtrados.slice(0, 12);
    _fatAutoIndex = _fatAutoFiltrados.length > 0 ? 0 : -1;
    lista.innerHTML = '';

    if (_fatAutoFiltrados.length === 0) {
        lista.innerHTML = '<div class="autocomplete-empty">Nenhum cliente encontrado.</div>';
    } else {
        _fatAutoFiltrados.forEach((c, idx) => {
            const div = document.createElement('div');
            div.className = `autocomplete-item${idx === _fatAutoIndex ? ' active' : ''}`;
            const badgeClass = c.tipo === 'MENSALISTA' ? 'badge-mensalista' : 'badge-avulso';
            div.innerHTML = `
                <span><strong>${escapeHtml(c.nome)}</strong></span>
                <span class="badge ${badgeClass}">${c.tipo === 'MENSALISTA' ? 'Mensalista' : 'Avulso'}</span>
            `;
            div.onmousedown = (e) => {
                e.preventDefault();
                selecionarFatClienteAutocomplete(c);
            };
            lista.appendChild(div);
        });
    }
    lista.style.display = 'block';
}

function destacarSugestaoFatAtiva() {
    const itens = document.querySelectorAll('#fat-cliente-sugestoes .autocomplete-item');
    itens.forEach((el, idx) => {
        el.classList.toggle('active', idx === _fatAutoIndex);
        if (idx === _fatAutoIndex) el.scrollIntoView({ block: 'nearest' });
    });
}

function selecionarFatClienteAutocomplete(cliente) {
    document.getElementById('fat-cliente-busca').value = cliente.nome;
    document.getElementById('fat-cliente').value = cliente.id;
    fecharSugestoesFatCliente();
    carregarPendentesFaturamento();
}

function fecharSugestoesFatCliente() {
    const lista = document.getElementById('fat-cliente-sugestoes');
    if (lista) lista.style.display = 'none';
    _fatAutoIndex = -1;
}

// ==================== AUTO-UPDATER (GITHUB RELEASES) ====================

let _ultimaInfoUpdate = null;

async function verificarAtualizacaoSilenciosa() {
    try {
        const res = await fetch('/api/sistema/atualizacao');
        const data = await res.json();
        if (data.sucesso && data.dados) {
            _ultimaInfoUpdate = data.dados;
            if (data.dados.disponivel) {
                const pill = document.getElementById('sidebar-update-pill');
                if (pill) {
                    pill.textContent = `⬆️ Atualizar para v${data.dados.versao_nova}`;
                    pill.style.display = 'block';
                }
                renderizarCardUpdate(data.dados);
            }
        }
    } catch (e) {
        // Silencioso em modo offline
    }
}

function irParaAtualizacao() {
    const backupNav = document.querySelector('.nav-item[data-tab="backup"]');
    if (backupNav) backupNav.click();
    if (_ultimaInfoUpdate) renderizarCardUpdate(_ultimaInfoUpdate);
}

async function verificarAtualizacoesManual() {
    const btn = document.getElementById('btn-check-update');
    const txt = document.getElementById('update-status-texto');
    if (btn) btn.disabled = true;
    if (txt) txt.innerHTML = 'Consultando GitHub Releases...';
    try {
        const res = await fetch('/api/sistema/atualizacao');
        const data = await res.json();
        if (data.sucesso && data.dados) {
            _ultimaInfoUpdate = data.dados;
            renderizarCardUpdate(data.dados);
        } else {
            if (txt) txt.innerText = data.erro || 'Erro ao verificar atualizações.';
        }
    } catch (e) {
        if (txt) txt.innerText = 'Sem conexão com a internet (modo offline).';
    } finally {
        if (btn) btn.disabled = false;
    }
}

function renderizarCardUpdate(info) {
    const txt = document.getElementById('update-status-texto');
    const btnApply = document.getElementById('btn-apply-update');
    const notasBox = document.getElementById('update-notas-box');
    if (!txt) return;

    if (info.disponivel) {
        const tam = info.tamanho_mb ? ` (${info.tamanho_mb} MB)` : '';
        txt.innerHTML = `Nova versão <strong style="color: var(--accent-terracotta);">v${escapeHtml(info.versao_nova)}</strong> disponível${tam}! Versão atual: <strong>v${escapeHtml(info.versao_atual)}</strong>.`;
        if (btnApply) btnApply.style.display = 'inline-flex';
        if (notasBox && info.notas) {
            notasBox.textContent = info.notas;
            notasBox.style.display = 'block';
        }
    } else {
        txt.innerHTML = `${escapeHtml(info.mensagem || 'Sistema atualizado.')} (Versão instalada: <strong>v${escapeHtml(info.versao_atual)}</strong>)`;
        if (btnApply) btnApply.style.display = 'none';
        if (notasBox) notasBox.style.display = 'none';
    }
}

async function aplicarAtualizacaoAgora() {
    if (!_ultimaInfoUpdate || !_ultimaInfoUpdate.download_url) return;
    if (!_ultimaInfoUpdate.modo_executavel) {
        alert('A atualização automática do .exe funciona apenas ao executar pelo legrug.exe.\nEm modo Python, rode "git pull" no terminal.');
        return;
    }
    if (!confirm(`Deseja atualizar o Legrug para a versão v${_ultimaInfoUpdate.versao_nova}?\n\nUm backup preventivo automático do banco será criado antes de reiniciar o aplicativo.`)) {
        return;
    }
    const btnApply = document.getElementById('btn-apply-update');
    const txt = document.getElementById('update-status-texto');
    if (btnApply) btnApply.disabled = true;
    if (txt) txt.innerHTML = 'Criando backup preventivo e baixando nova versão... Aguarde alguns segundos.';

    try {
        const res = await fetch('/api/sistema/atualizar', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ download_url: _ultimaInfoUpdate.download_url })
        });
        const data = await res.json();
        if (data.sucesso) {
            mostrarToast('Atualização baixada! Reiniciando o Legrug...');
            if (txt) txt.innerHTML = escapeHtml(data.dados.mensagem);
        } else {
            alert(data.erro || 'Erro ao aplicar atualização.');
            if (btnApply) btnApply.disabled = false;
        }
    } catch (e) {
        alert('Falha durante o download da atualização.');
        if (btnApply) btnApply.disabled = false;
    }
}

// ==================== EXPORTAÇÃO & IMPORTAÇÃO CSV (CLIENTES, SERVIÇOS, ORDENS) ====================

let _csvImportSetor = null;

const _CSV_NOMES = {
    clientes: 'clientes_legrug.csv',
    servicos: 'tabela_precos_legrug.csv',
    ordens: 'ordens_servico_legrug.csv'
};

async function exportarCsvSetor(setor) {
    if (!['clientes', 'servicos', 'ordens'].includes(setor)) return;
    const nomeArquivo = _CSV_NOMES[setor] || `${setor}_legrug.csv`;
    try {
        // 1. Em janela nativa Windows (pywebview), tenta diálogo nativo "Salvar como..."
        if (window.pywebview?.api?.salvar_arquivo_texto) {
            const res = await fetch(`/api/csv/exportar/${setor}`);
            if (!res.ok) {
                alert('Erro ao gerar arquivo CSV no servidor.');
                return;
            }
            const conteudo = await res.text();
            const salvo = await window.pywebview.api.salvar_arquivo_texto(nomeArquivo, conteudo);
            if (salvo?.cancelado) return;
            if (salvo?.sucesso) {
                mostrarToast(`CSV salvo em: ${salvo.caminho}`);
                return;
            }
        }

        // 2. Fallback garantido no Windows: salva direto em Downloads e abre a pasta selecionando o arquivo
        const resLocal = await fetch(`/api/csv/salvar-local/${setor}`, { method: 'POST' });
        const dataLocal = await resLocal.json();
        if (dataLocal.sucesso) {
            mostrarToast(`CSV salvo em: ${dataLocal.dados.caminho}`);
            return;
        }
        alert(dataLocal.erro || 'Erro ao exportar CSV.');
    } catch (e) {
        alert('Falha ao exportar arquivo CSV.');
    }
}

function abrirSeletorImportarCsv(setor) {
    if (!['clientes', 'servicos', 'ordens'].includes(setor)) return;
    _csvImportSetor = setor;
    const input = document.getElementById('csv-import-file-input');
    if (input) {
        input.value = '';
        input.click();
    }
}

async function processarImportacaoCsv(event) {
    const file = event.target.files?.[0];
    const setor = _csvImportSetor;
    if (!file || !setor) return;

    try {
        const buffer = await file.arrayBuffer();
        let texto = new TextDecoder('utf-8', { fatal: false }).decode(buffer);
        // Fallback para arquivos salvos em ANSI/Windows-1252 no Excel
        if (texto.includes('\uFFFD')) {
            texto = new TextDecoder('windows-1252').decode(buffer);
        }

        const res = await fetch(`/api/csv/importar/${setor}`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ conteudo_csv: texto })
        });
        const data = await res.json();
        if (!data.sucesso) {
            alert(data.erro || 'Erro ao importar arquivo CSV.');
            return;
        }

        const d = data.dados;
        const resumo = [
            `Importação de ${setor.toUpperCase()} concluída!`,
            `Backup preventivo: ${d.backup_preventivo}`,
            `Linhas lidas: ${d.total_linhas}`,
            `Criados: ${d.criados ?? 0}`,
            d.atualizados !== undefined ? `Atualizados: ${d.atualizados}` : null,
            d.clientes_criados ? `Clientes criados automaticamente: ${d.clientes_criados}` : null,
            d.servicos_criados ? `Serviços criados automaticamente: ${d.servicos_criados}` : null,
            d.erros && d.erros.length > 0 ? `\nAvisos/Erros (${d.erros.length}):\n- ${d.erros.slice(0, 5).join('\n- ')}` : null
        ].filter(Boolean).join('\n');

        alert(resumo);
        carregarClientes();
        carregarServicos();
        carregarOrdensDoMes();
        carregarBackups();
    } catch (e) {
        alert('Falha ao ler ou importar o arquivo CSV.');
    }
}
