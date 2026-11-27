// Script de preenchimento dinâmico e exportação PDF da Nota de Cobrança
(function () {
    const dados = window.__DADOS_NOTA__;
    if (!dados) return;

    function setText(id, valor) {
        const el = document.getElementById(id);
        if (el) el.textContent = valor ?? '';
    }

    // Empresa
    const emp = dados.empresa || {};
    setText('emp-nome', emp.nome_empresa || 'GRÃO A DOIS HUNTERS — TORREFAÇÃO');
    setText('emp-slogan', emp.slogan || 'PESSOAS • HISTÓRIA • TERRITÓRIO');
    setText('emp-endereco', emp.endereco || '');
    setText('emp-cnpj', emp.cnpj ? `CNPJ: ${emp.cnpj}` : '');
    setText('emp-contato', `Contato: ${emp.telefone || ''}  •  E-mail: ${emp.email || ''}`);
    setText('pix-chave', emp.chave_pix || 'Consulte chave PIX com a torrefação');
    setText('assinatura-resp', emp.responsavel || 'Responsável — Grão a Dois');

    // Cabeçalho da Nota
    setText('nota-numero', dados.numero_nota);
    setText('nota-emissao', dados.data_emissao_formatada);
    setText('nota-referencia', dados.referencia_texto || 'Cobrança de Serviços');

    const statusTag = document.getElementById('nota-status');
    if (statusTag) {
        statusTag.textContent = dados.status === 'PAGA' ? 'PAGA' : 'EM ABERTO';
        statusTag.className = `nota-status-tag tag-${dados.status}`;
    }

    // Cliente
    setText('cli-nome', dados.cliente_nome);
    setText('assinatura-cli', `Cliente: ${dados.cliente_nome}`);
    const contatoPartes = [];
    if (dados.cliente_telefone) contatoPartes.push(`Tel/WhatsApp: ${dados.cliente_telefone}`);
    if (dados.cliente_email) contatoPartes.push(`E-mail: ${dados.cliente_email}`);
    setText('cli-contato', contatoPartes.join('  •  ') || 'Cadastro local');

    // Itens da Tabela
    const tbody = document.getElementById('nota-itens-body');
    if (tbody && Array.isArray(dados.itens)) {
        tbody.innerHTML = '';
        dados.itens.forEach((item) => {
            const tr = document.createElement('tr');
            const rendHtml = item.rendimento_descricao
                ? `<span class="item-obs">${escapeHtml(item.rendimento_descricao)}</span>`
                : '';
            const obsHtml = item.observacoes
                ? `<span class="item-obs">OBS: ${escapeHtml(item.observacoes)}</span>`
                : '';
            tr.innerHTML = `
                <td>${escapeHtml(item.data_entrada_formatada)}</td>
                <td><strong>${escapeHtml(item.servico_nome)}</strong>${rendHtml}${obsHtml}</td>
                <td class="num">${escapeHtml(item.peso_formatado)}</td>
                <td class="num">${escapeHtml(item.preco_unitario_formatado)}</td>
                <td class="num"><strong>${escapeHtml(item.valor_total_formatado)}</strong></td>
            `;
            tbody.appendChild(tr);
        });
    }

    // Totais
    setText('total-peso', dados.peso_total_formatado);
    setText('total-bruto', dados.valor_bruto_formatado);
    setText('total-desconto', dados.desconto_extra_formatado);
    setText('total-liquido', dados.valor_liquido_formatado);

    const obsEl = document.getElementById('nota-observacoes');
    if (obsEl) {
        obsEl.textContent = dados.observacoes
            ? `Observações: ${dados.observacoes}`
            : 'Serviços calculados sobre o peso de café verde (cru) na entrada.';
    }

    document.title = `Nota ${dados.numero_nota} — ${dados.cliente_nome}`;

    function escapeHtml(text) {
        const map = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#039;' };
        return String(text ?? '').replace(/[&<>"']/g, (m) => map[m]);
    }
})();

function exportarPDF() {
    window.print();
}

function copiarChavePix() {
    const chave = document.getElementById('pix-chave')?.textContent || '';
    if (!chave) return;
    navigator.clipboard?.writeText(chave).then(() => {
        alert('Chave PIX copiada para a área de transferência!');
    });
}
