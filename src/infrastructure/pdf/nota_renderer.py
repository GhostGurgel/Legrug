"""Motor de Renderização de Nota de Cobrança Personalizada (HTML/CSS/JS -> PDF) com Fallback."""
import json
from pathlib import Path
from typing import Any, Dict

from src.config import PRINT_TEMPLATES_DIR

PLACEHOLDER_JSON = "/*__DADOS_NOTA_JSON__*/{}"

# Fallback embutido (Regra Inviolável: garante emissão mesmo se o template externo for corrompido)
FALLBACK_HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="UTF-8">
<title>Nota de Cobrança (Fallback)</title>
<style>
  body { font-family: Arial, sans-serif; margin: 24px; color: #111; }
  h1 { margin-bottom: 4px; }
  table { width: 100%; border-collapse: collapse; margin-top: 16px; }
  th, td { border: 1px solid #ccc; padding: 8px; text-align: left; }
  th { background: #222; color: #fff; }
  .total { font-size: 18px; font-weight: bold; margin-top: 16px; text-align: right; }
  @media print { .no-print { display: none; } }
</style>
</head>
<body>
  <div class="no-print" style="margin-bottom:16px;">
    <button onclick="window.print()">Exportar / Salvar PDF</button>
    <small style="color:#a00;margin-left:10px;">(Modo Fallback Ativado — Verifique src/presentation/print_templates/nota_servico.html)</small>
  </div>
  <h1 id="titulo">Nota de Cobrança</h1>
  <div id="info"></div>
  <table>
    <thead><tr><th>Data</th><th>Serviço</th><th>Kg Verde</th><th>Total</th></tr></thead>
    <tbody id="itens"></tbody>
  </table>
  <div class="total" id="total"></div>
  <script>
    const d = /*__DADOS_NOTA_JSON__*/{};
    document.getElementById('titulo').textContent = 'Nota ' + (d.numero_nota || '') + ' — ' + (d.cliente_nome || '');
    document.getElementById('info').textContent = 'Emissão: ' + (d.data_emissao_formatada || '') + ' | PIX: ' + ((d.empresa && d.empresa.chave_pix) || '');
    const tb = document.getElementById('itens');
    (d.itens || []).forEach(i => {
      const tr = document.createElement('tr');
      tr.innerHTML = '<td>'+i.data_entrada_formatada+'</td><td>'+i.servico_nome+'</td><td>'+i.peso_formatado+'</td><td>'+i.valor_total_formatado+'</td>';
      tb.appendChild(tr);
    });
    document.getElementById('total').textContent = 'TOTAL A PAGAR: ' + (d.valor_liquido_formatado || '');
  </script>
</body>
</html>
"""


class NotaCobrancaRenderer:
    """Carrega template editável em disco, injeta payload JSON e aplica fallback seguro."""

    def __init__(self, templates_dir: Path = PRINT_TEMPLATES_DIR) -> None:
        self.templates_dir = templates_dir

    def renderizar_html(self, dados_nota: Dict[str, Any]) -> str:
        """Retorna o HTML completo pronto para visualização e exportação em PDF."""
        template_path = self.templates_dir / "nota_servico.html"
        template_html = self._carregar_template_seguro(template_path)

        # Escapa </script> para prevenir quebra de script inline
        json_seguro = json.dumps(dados_nota, ensure_ascii=False).replace("</", "<\\/")
        return template_html.replace(PLACEHOLDER_JSON, json_seguro, 1)

    def _carregar_template_seguro(self, template_path: Path) -> str:
        try:
            if not template_path.exists():
                return FALLBACK_HTML_TEMPLATE
            conteudo = template_path.read_text(encoding="utf-8")
            if PLACEHOLDER_JSON not in conteudo or "<html" not in conteudo.lower():
                return FALLBACK_HTML_TEMPLATE
            return conteudo
        except Exception:
            return FALLBACK_HTML_TEMPLATE
