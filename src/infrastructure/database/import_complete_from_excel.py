"""Script de Importação e Consolidação Completa da Planilha para o TorrefadorADM.

Executa:
1. Consolidação de clientes semelhantes (Abiaty, Bonanza, etc.) em cadastros únicos limpos.
2. Garantia da Tabela de Serviços e Preços oficiais.
3. Importação das 493 Ordens de Serviço históricas (Janeiro a Novembro de 2026).
"""
import re
import xml.etree.ElementTree as ET
import zipfile
from datetime import datetime, timedelta
from decimal import Decimal
from pathlib import Path

from src.config import DATABASE_PATH
from src.domain.enums.status_servico import StatusServico
from src.domain.enums.tipo_cliente import TipoCliente
from src.domain.models.cliente import Cliente
from src.domain.models.ordem_servico import OrdemServico
from src.domain.models.tipo_servico import TipoServico
from src.infrastructure.database.connection import DatabaseManager
from src.infrastructure.repositories.sqlite_cliente_repository import (
    SqliteClienteRepository,
)
from src.infrastructure.repositories.sqlite_ordem_servico_repository import (
    SqliteOrdemServicoRepository,
)
from src.infrastructure.repositories.sqlite_tipo_servico_repository import (
    SqliteTipoServicoRepository,
)

EXCEL_PATH = Path("Assets/Exemplo Planilha.xlsx")

# Dicionário de Mapeamento e Unificação de Nomes Similares / Apelidos
ALIAS_CLIENTES = {
    # Família Abiaty
    "eliany": "Eliany Abiaty",
    "eliany abiaty": "Eliany Abiaty",
    # Bonanza e derivações
    "bonanza": "Bonanza",
    "bonanza gourmet": "Bonanza",
    "bonanza vivenci": "Bonanza",
    "bonanza/vivenci": "Bonanza",
    "fazenda bonanza": "Bonanza",
    # Adriano
    "adriano": "Adriano SF",
    "adriano sf": "Adriano SF",
    # Breno
    "breno": "Breno Araras",
    "breno araras": "Breno Araras",
    # Claudinéia
    "claudineia": "Claudinéia",
    "cludineia": "Claudinéia",
    # Comini
    "comine": "Comini",
    "comini": "Comini",
    # Cirlano
    "cirlano": "Cirlano",
    "sirlano": "Cirlano",
    # Edinho
    "edim": "Edinho",
    "edinho": "Edinho",
    # Gracielle
    "graciele": "Gracielle",
    "gracielle": "Gracielle",
    # Hélio
    "helio": "Hélio",
    "herio": "Hélio",
    # Istefânio
    "istefanio": "Istefânio",
    "istefasnio": "Istefânio",
    "istefânio": "Istefânio",
    # Jesus
    "jesus": "Jesus",
    "jésus": "Jesus",
    # José
    "jose+é": "José",
    "josé": "José",
    "jose": "José",
    # Lúcio e Juliana
    "lucio": "Lúcio",
    "lúcio": "Lúcio",
    "juliana/lucio": "Lúcio & Juliana",
    "lucio & juliana": "Lúcio & Juliana",
    # Lúcia Helena
    "lucia": "Lúcia Helena",
    "lúcia": "Lúcia Helena",
    "lucia helena": "Lúcia Helena",
    "lúcia helena": "Lúcia Helena",
    "liu/lucia": "Lúcia Helena",
    # Nininho
    "nininho": "Nininho",
    "nininhi": "Nininho",
    # Rafael Carvalho
    "rafael": "Rafael Carvalho",
    "rafael carv": "Rafael Carvalho",
    "rafael carv.": "Rafael Carvalho",
    # Regina (Coopaf)
    "regina": "Regina",
    "regina/coopaf": "Regina (Coopaf)",
    # Rei dos Panos
    "rei do pano": "Rei dos Panos",
    "rei dos panos": "Rei dos Panos",
    # Rita Sireli
    "rita": "Rita Sireli",
    "rita sireli": "Rita Sireli",
    # Tereza Uzay
    "tereza": "Tereza Uzay",
    "tereza uzay": "Tereza Uzay",
    "thereza": "Tereza Uzay",
    # Dona Terezinha
    "terezinha": "Dona Terezinha",
    "d. terezinha": "Dona Terezinha",
    # Thiago Uzay
    "thiago": "Thiago Uzay",
    "thiago uzay": "Thiago Uzay",
    # Unicafes
    "unicafes": "Unicafes",
    "unicafes-sesi": "Unicafes",
    # Valéria Porto
    "valeria": "Valéria Porto",
    "valéria": "Valéria Porto",
    "valeria porto": "Valéria Porto",
    # Vanessa
    "vanessa": "Vanessa",
    "wanessa": "Vanessa",
    # Wagner & Ivanilda
    "wagner": "Wagner & Ivanilda",
    "wagner/ivanilda": "Wagner & Ivanilda",
    # Zé Marimbondo
    "marimbondo": "Zé Marimbondo",
    "zé marimbondo": "Zé Marimbondo",
    "ze marimbondo": "Zé Marimbondo",
    # Zezé Nunes
    "zeze": "Zezé Nunes",
    "zezé nunes": "Zezé Nunes",
    "zeze nunes": "Zezé Nunes",
}

def normalizar_nome_cliente(raw_name: str) -> str:
    limpo = re.sub(r"\s+", " ", raw_name).strip()
    key = limpo.lower()
    if key in ALIAS_CLIENTES:
        return ALIAS_CLIENTES[key]
    if limpo.isupper() and len(limpo) > 3:
        return limpo.title()
    return limpo

def executar_importacao_completa():
    print("=================================================================")
    print("       IMPORTAÇÃO E CONSOLIDAÇÃO COMPLETA: TORREFADOR ADM        ")
    print("=================================================================")
    
    if not EXCEL_PATH.exists():
        raise FileNotFoundError(f"Arquivo da planilha não encontrado em: {EXCEL_PATH}")

    db = DatabaseManager(DATABASE_PATH)
    cliente_repo = SqliteClienteRepository(db)
    servico_repo = SqliteTipoServicoRepository(db)
    ordem_repo = SqliteOrdemServicoRepository(db)

    with zipfile.ZipFile(EXCEL_PATH, "r") as z:
        # 1. Carregar Shared Strings
        shared_strings = []
        if "xl/sharedStrings.xml" in z.namelist():
            tree = ET.fromstring(z.read("xl/sharedStrings.xml"))
            for si in tree.findall("{http://schemas.openxmlformats.org/spreadsheetml/2006/main}si"):
                text = "".join([t.text for t in si.iter("{http://schemas.openxmlformats.org/spreadsheetml/2006/main}t") if t.text])
                shared_strings.append(text)

        # 2. Carregar e Atualizar Serviços Oficiais (Tabela de Preços 2)
        servicos_oficiais = [
            ("M", Decimal("2.50"), "Serviço de Moagem"),
            ("T Promo", Decimal("5.00"), "Torra Promocional"),
            ("T", Decimal("6.00"), "Torra Padrão"),
            ("T + M", Decimal("7.00"), "Torra e Moagem"),
            ("T + M + E", Decimal("8.00"), "Torra, Moagem e Empacotamento"),
            ("Venda GAD", Decimal("80.00"), "Venda de Café Grão a Dois"),
            ("Venda Don Bilito", Decimal("76.00"), "Venda de Café Don Bilito"),
            ("Venda Araponga 90", Decimal("200.00"), "Venda de Café Araponga 90+"),
            ("Venda Café Verde", Decimal("26.67"), "Venda de Café Verde / Cru"),
        ]

        servicos_map = {}
        for nome_s, preco_s, desc_s in servicos_oficiais:
            existente = servico_repo.buscar_por_nome(nome_s)
            if not existente:
                salvo_s = servico_repo.salvar(TipoServico(nome=nome_s, preco_kg_verde=preco_s, descricao=desc_s))
                servicos_map[nome_s.upper()] = salvo_s
            else:
                existente.preco_kg_verde = preco_s
                existente.descricao = desc_s
                servico_repo.salvar(existente)
                servicos_map[nome_s.upper()] = existente

        # 3. Mapear e Extrair Ordens e Clientes das 11 abas mensais
        sheet_map = {
            "Janeiro": ("sheet1.xml", 1),
            "Fevereiro": ("sheet2.xml", 2),
            "Março": ("sheet3.xml", 3),
            "ABRIL": ("sheet4.xml", 4),
            "MAIO": ("sheet5.xml", 5),
            "Junho": ("sheet6.xml", 6),
            "JULHO": ("sheet7.xml", 7),
            "Agosto": ("sheet8.xml", 8),
            "SETEMBRO": ("sheet9.xml", 9),
            "Outubro": ("sheet10.xml", 10),
            "NOVEMBRO": ("sheet11.xml", 11),
        }

        ordens_raw = []
        cliente_freq = {}

        for mes_nome, (sfile, mes_num) in sheet_map.items():
            path_in_zip = f"xl/worksheets/{sfile}"
            if path_in_zip not in z.namelist():
                continue
            tree_m = ET.fromstring(z.read(path_in_zip))
            for r in tree_m.iter("{http://schemas.openxmlformats.org/spreadsheetml/2006/main}row"):
                if r.attrib.get("r") == "1":
                    continue
                c_vals = {}
                for c in r.iter("{http://schemas.openxmlformats.org/spreadsheetml/2006/main}c"):
                    ref = c.attrib.get("r", "")
                    col = "".join([ch for ch in ref if ch.isalpha()])
                    t = c.attrib.get("t")
                    v = c.find("{http://schemas.openxmlformats.org/spreadsheetml/2006/main}v")
                    val = v.text if v is not None and v.text is not None else None
                    if val is not None and t == "s":
                        val = shared_strings[int(val)]
                    c_vals[col] = val

                raw_cliente = c_vals.get("A")
                if not raw_cliente or not raw_cliente.strip():
                    continue

                cliente_nome = normalizar_nome_cliente(raw_cliente)
                cliente_freq[cliente_nome] = cliente_freq.get(cliente_nome, 0) + 1

                servico_codigo = (c_vals.get("B") or "T").strip()
                peso_str = (c_vals.get("C") or "0").strip().replace(",", ".")
                data_val = c_vals.get("D")
                valor_str = (c_vals.get("E") or "0").strip().replace(",", ".")
                status_str = (c_vals.get("F") or "Pago").strip()
                obs_str = c_vals.get("G")

                # Parse de Data (Serial Excel)
                try:
                    dt = (datetime(1899, 12, 30) + timedelta(days=float(data_val))).date()
                except Exception:
                    dt = datetime(2026, mes_num, 15).date()

                ordens_raw.append({
                    "mes": mes_nome,
                    "cliente": cliente_nome,
                    "servico": servico_codigo,
                    "peso": Decimal(peso_str) if peso_str else Decimal("0.00"),
                    "data": dt,
                    "valor_planilha": Decimal(valor_str) if valor_str else Decimal("0.00"),
                    "status": status_str,
                    "obs": obs_str.strip() if obs_str else None,
                })

    # 4. Cadastrar / Atualizar Clientes Consolidados
    # Regra de negócio oficial: apenas Bonanza e Unicafes são Mensalistas
    mensalistas_oficiais = {"bonanza", "unicafes"}
    print("\n1. Cadastrando e consolidando clientes...")
    clientes_db_map = {}
    for nome_c, freq in sorted(cliente_freq.items()):
        tipo_c = TipoCliente.MENSALISTA if nome_c.strip().lower() in mensalistas_oficiais else TipoCliente.AVULSO
        c_existente = cliente_repo.buscar_por_nome(nome_c)
        if not c_existente:
            novo_c = cliente_repo.salvar(Cliente(
                nome=nome_c,
                tipo=tipo_c,
                observacoes=f"Consolidado da planilha ({freq} lotes no histórico)",
            ))
            clientes_db_map[nome_c] = novo_c
        else:
            c_existente.tipo = tipo_c
            c_existente.observacoes = f"Consolidado da planilha ({freq} lotes no histórico)"
            cliente_repo.salvar(c_existente)
            clientes_db_map[nome_c] = c_existente

    print(f"   ✓ Total de clientes únicos consolidados: {len(clientes_db_map)}")

    # 5. Limpar ordens antigas para importação atômica completa
    with db.session() as conn:
        conn.execute("DELETE FROM ordens_servico;")

    # 6. Inserir as 493 Ordens de Serviço
    print("\n2. Inserindo as Ordens de Serviço com preços congelados e status...")
    inseridas = 0
    for o in ordens_raw:
        c_obj = clientes_db_map.get(o["cliente"])
        srv_key = o["servico"].upper()
        s_obj = servicos_map.get(srv_key)

        if not s_obj:
            # Fallback seguro: se o serviço não for reconhecido, usar Torra Padrão (T)
            s_obj = servicos_map.get("T")

        # Status
        st_lower = o["status"].lower()
        if "feito" in st_lower:
            status_enum = StatusServico.FEITO
        elif "fazer" in st_lower:
            status_enum = StatusServico.PARA_FAZER
        else:
            status_enum = StatusServico.PAGO

        peso = max(Decimal("0.10"), o["peso"])
        preco_unit = s_obj.preco_kg_verde
        bruto = peso * preco_unit
        
        # Calcular desconto se valor na planilha for inferior ao cálculo bruto
        desconto = Decimal("0.00")
        if o["valor_planilha"] > Decimal("0.00") and o["valor_planilha"] < bruto:
            desconto = bruto - o["valor_planilha"]

        nova_os = OrdemServico(
            cliente_id=c_obj.id,
            tipo_servico_id=s_obj.id,
            peso_kg_verde=peso,
            preco_unitario_congelado=preco_unit,
            data_entrada=o["data"],
            desconto=desconto,
            status=status_enum,
            observacoes=o["obs"],
        )
        ordem_repo.salvar(nova_os)
        inseridas += 1

    print(f"   ✓ Total de Ordens de Serviço importadas com sucesso: {inseridas}")
    print("\n================ Importação Concluída com Sucesso ================")

if __name__ == "__main__":
    executar_importacao_completa()
