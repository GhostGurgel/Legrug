"""Script para analisar Assets/Exemplo Planilha.xlsx e popular clientes e tabela de serviços."""
import os
import re
import xml.etree.ElementTree as ET
import zipfile
from decimal import Decimal
from pathlib import Path
from src.config import DATABASE_PATH
from src.domain.enums.tipo_cliente import TipoCliente
from src.infrastructure.database.connection import DatabaseManager
from src.infrastructure.repositories.sqlite_cliente_repository import SqliteClienteRepository
from src.infrastructure.repositories.sqlite_tipo_servico_repository import SqliteTipoServicoRepository
from src.domain.models.cliente import Cliente
from src.domain.models.tipo_servico import TipoServico

EXCEL_PATH = Path("Assets/Exemplo Planilha.xlsx")

def extrair_dados_excel():
    """Lê a planilha Excel descompactando o formato OpenXML."""
    if not EXCEL_PATH.exists():
        raise FileNotFoundError(f"Arquivo não encontrado: {EXCEL_PATH}")

    with zipfile.ZipFile(EXCEL_PATH, "r") as z:
        # 1. Carregar Shared Strings
        shared_strings = []
        if "xl/sharedStrings.xml" in z.namelist():
            tree = ET.fromstring(z.read("xl/sharedStrings.xml"))
            for si in tree.findall("{http://schemas.openxmlformats.org/spreadsheetml/2006/main}si"):
                text = "".join([t.text for t in si.iter("{http://schemas.openxmlformats.org/spreadsheetml/2006/main}t") if t.text])
                shared_strings.append(text)

        # 2. Carregar Serviços da 'Tabela de Preços 2' (sheet13.xml)
        servicos = []
        if "xl/worksheets/sheet13.xml" in z.namelist():
            tree_s13 = ET.fromstring(z.read("xl/worksheets/sheet13.xml"))
            for r in tree_s13.iter("{http://schemas.openxmlformats.org/spreadsheetml/2006/main}row"):
                idx = r.attrib.get("r")
                if idx == "1":  # cabeçalho
                    continue
                col_a = None
                col_b = None
                for c in r.iter("{http://schemas.openxmlformats.org/spreadsheetml/2006/main}c"):
                    ref = c.attrib.get("r", "")
                    col = "".join([ch for ch in ref if ch.isalpha()])
                    t = c.attrib.get("t")
                    v = c.find("{http://schemas.openxmlformats.org/spreadsheetml/2006/main}v")
                    val = v.text if v is not None and v.text is not None else None
                    if val is not None and t == "s":
                        val = shared_strings[int(val)]
                    
                    if col == "A":
                        col_a = val
                    elif col == "B":
                        col_b = val

                if col_a and col_b:
                    nome_srv = col_a.strip()
                    try:
                        preco_dec = Decimal(str(col_b).strip())
                        servicos.append((nome_srv, preco_dec))
                    except Exception:
                        pass

        # 3. Carregar Clientes das abas mensais
        sheet_map = {
            "Janeiro": "sheet1.xml", "Fevereiro": "sheet2.xml", "Março": "sheet3.xml",
            "ABRIL": "sheet4.xml", "MAIO": "sheet5.xml", "Junho": "sheet6.xml",
            "JULHO": "sheet7.xml", "Agosto": "sheet8.xml", "SETEMBRO": "sheet9.xml",
            "Outubro": "sheet10.xml", "NOVEMBRO": "sheet11.xml"
        }

        # Mapeamento explícito de apelidos/variações para cliente único
        alias_clientes = {
            "bonanza": "Bonanza",
            "bonanza gourmet": "Bonanza",
            "bonanza vivenci": "Bonanza",
            "bonanza/vivenci": "Bonanza",
            "fazenda bonanza": "Bonanza",
            "jose+é": "José",
        }

        # Contagem de ocorrências por cliente para inferir Mensalistas vs Avulsos
        cliente_freq = {}
        cliente_nomes_orig = {}

        for m_name, sfile in sheet_map.items():
            path_in_zip = f"xl/worksheets/{sfile}"
            if path_in_zip not in z.namelist():
                continue
            tree_m = ET.fromstring(z.read(path_in_zip))
            for r in tree_m.iter("{http://schemas.openxmlformats.org/spreadsheetml/2006/main}row"):
                if r.attrib.get("r") == "1":
                    continue
                for c in r.iter("{http://schemas.openxmlformats.org/spreadsheetml/2006/main}c"):
                    ref = c.attrib.get("r", "")
                    if ref.startswith("A"):
                        t = c.attrib.get("t")
                        v = c.find("{http://schemas.openxmlformats.org/spreadsheetml/2006/main}v")
                        val = v.text if v is not None and v.text is not None else None
                        if val is not None and t == "s":
                            val = shared_strings[int(val)]
                        
                        if val and val.strip():
                            raw_nome = val.strip()
                            chave_norm = re.sub(r"\s+", " ", raw_nome).strip().lower()
                            
                            # Aplicar unificação de apelidos
                            if chave_norm in alias_clientes:
                                nome_unificado = alias_clientes[chave_norm]
                                chave = nome_unificado.lower()
                                cliente_freq[chave] = cliente_freq.get(chave, 0) + 1
                                cliente_nomes_orig[chave] = nome_unificado
                            else:
                                chave = chave_norm
                                cliente_freq[chave] = cliente_freq.get(chave, 0) + 1
                                if chave not in cliente_nomes_orig:
                                    cliente_nomes_orig[chave] = raw_nome
                                else:
                                    atual = cliente_nomes_orig[chave]
                                    if atual.isupper() and not raw_nome.isupper():
                                        cliente_nomes_orig[chave] = raw_nome

        return servicos, cliente_nomes_orig, cliente_freq

def executar_seed():
    print("Iniciando extração e sincronização a partir de Assets/Exemplo Planilha.xlsx...")
    servicos, clientes_dict, cliente_freq = extrair_dados_excel()

    db = DatabaseManager(DATABASE_PATH)
    servico_repo = SqliteTipoServicoRepository(db)
    cliente_repo = SqliteClienteRepository(db)

    # Descrições amigáveis para os códigos de serviço da planilha
    descricoes = {
        "M": "Serviço de Moagem",
        "T Promo": "Torra Promocional",
        "T": "Torra Padrão",
        "T + M": "Torra e Moagem",
        "T + M + E": "Torra, Moagem e Empacotamento",
        "Venda GAD": "Venda de Café Grão a Dois",
        "Venda Don Bilito": "Venda de Café Don Bilito",
        "Venda Araponga 90": "Venda de Café Araponga 90+",
        "Venda Café Verde": "Venda de Café Verde / Cru",
    }

    # 1. Inserir ou Atualizar Serviços
    total_servicos_novos = 0
    for nome_srv, preco_dec in servicos:
        existente = servico_repo.buscar_por_nome(nome_srv)
        desc = descricoes.get(nome_srv, f"Serviço {nome_srv}")
        if not existente:
            novo = TipoServico(nome=nome_srv, preco_kg_verde=preco_dec, descricao=desc)
            servico_repo.salvar(novo)
            total_servicos_novos += 1
            print(f"  + Serviço cadastrado: {nome_srv} (R$ {preco_dec:.2f}/kg)")
        else:
            existente.preco_kg_verde = preco_dec
            existente.descricao = desc
            servico_repo.salvar(existente)

    # 2. Inserir ou Atualizar Clientes
    total_clientes_novos = 0
    for chave, nome_display in sorted(clientes_dict.items(), key=lambda x: x[1].lower()):
        existente = cliente_repo.buscar_por_nome(nome_display)
        if not existente:
            freq = cliente_freq.get(chave, 0)
            # Clientes com alta frequência de lotes no ano são classificados como Mensalistas
            tipo = TipoCliente.MENSALISTA if freq >= 5 else TipoCliente.AVULSO
            
            # Formatação de nome limpa se estiver tudo em maiúsculo
            nome_final = nome_display.title() if nome_display.isupper() and len(nome_display) > 3 else nome_display

            novo_c = Cliente(
                nome=nome_final,
                tipo=tipo,
                observacoes=f"Importado da planilha ({freq} registros de lotes no histórico)",
            )
            cliente_repo.salvar(novo_c)
            total_clientes_novos += 1

    print("\n================ Sincronização Concluída ================")
    print(f"Serviços processados: {len(servicos)} (Novos: {total_servicos_novos})")
    print(f"Clientes cadastrados: {len(clientes_dict)} (Novos: {total_clientes_novos})")
    print("=========================================================")

if __name__ == "__main__":
    executar_seed()
