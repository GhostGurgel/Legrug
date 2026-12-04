"""Implementação SQLite do repositório de Faturas com transações atômicas em lote."""
from datetime import datetime
from decimal import Decimal
from typing import Any, Dict, List, Optional

from src.domain.enums.status_servico import StatusServico
from src.domain.models.fatura_cobranca import FaturaCobranca
from src.domain.repositories.fatura_repository import FaturaRepository
from src.infrastructure.database.connection import DatabaseManager


class SqliteFaturaRepository(FaturaRepository):
    """Persistência atômica de faturas de cobrança e baixa em lote."""

    def __init__(self, db_manager: DatabaseManager) -> None:
        self.db_manager = db_manager

    def criar_fatura_com_ordens(
        self, fatura: FaturaCobranca, marcar_pago: bool = False
    ) -> FaturaCobranca:
        if not fatura.itens_ids:
            raise ValueError("Selecione pelo menos um serviço para gerar a nota de cobrança.")

        agora = datetime.now().isoformat()
        status_final = "PAGA" if marcar_pago else "EMITIDA"
        pago_em = agora if marcar_pago else None

        with self.db_manager.session() as conn:
            cursor = conn.cursor()

            # Gera número sequencial legível: OS-AAAA-XXXX
            ano = fatura.data_emissao.year
            cursor.execute("SELECT COUNT(*) FROM faturas_cobranca WHERE numero_nota LIKE ?", (f"OS-{ano}-%",))
            seq = cursor.fetchone()[0] + 1
            numero_nota = fatura.numero_nota or f"OS-{ano}-{seq:04d}"

            cursor.execute(
                """
                INSERT INTO faturas_cobranca (
                    numero_nota, cliente_id, data_emissao, referencia_mes, referencia_ano,
                    peso_total_kg, valor_bruto, desconto_extra, valor_liquido, status,
                    observacoes, criado_em, pago_em
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    numero_nota,
                    fatura.cliente_id,
                    fatura.data_emissao.isoformat(),
                    fatura.referencia_mes,
                    fatura.referencia_ano,
                    str(fatura.peso_total_kg),
                    str(fatura.valor_bruto),
                    str(fatura.desconto_extra),
                    str(fatura.valor_liquido),
                    status_final,
                    fatura.observacoes,
                    agora,
                    pago_em,
                ),
            )
            fatura_id = cursor.lastrowid
            fatura.id = fatura_id
            fatura.numero_nota = numero_nota
            fatura.status = status_final
            fatura.criado_em = datetime.fromisoformat(agora)
            if pago_em:
                fatura.pago_em = datetime.fromisoformat(pago_em)

            # Vincula todas as OSs selecionadas na mesma transação atômica
            placeholders = ",".join("?" for _ in fatura.itens_ids)
            if marcar_pago:
                cursor.execute(
                    f"""
                    UPDATE ordens_servico
                    SET fatura_id = ?, status = ?, atualizado_em = ?
                    WHERE id IN ({placeholders})
                    """,
                    [fatura_id, StatusServico.PAGO.value, agora, *fatura.itens_ids],
                )
            else:
                cursor.execute(
                    f"""
                    UPDATE ordens_servico
                    SET fatura_id = ?, atualizado_em = ?
                    WHERE id IN ({placeholders})
                    """,
                    [fatura_id, agora, *fatura.itens_ids],
                )

        return fatura

    def marcar_fatura_paga_em_lote(self, fatura_id: int) -> Optional[FaturaCobranca]:
        """REGRA INVIOLÁVEL: Baixa atômica da fatura e de todas as OSs vinculadas."""
        agora = datetime.now().isoformat()
        with self.db_manager.session() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM faturas_cobranca WHERE id = ?", (fatura_id,))
            row = cursor.fetchone()
            if not row:
                return None

            cursor.execute(
                "UPDATE faturas_cobranca SET status = 'PAGA', pago_em = ? WHERE id = ?",
                (agora, fatura_id),
            )
            cursor.execute(
                "UPDATE ordens_servico SET status = ?, atualizado_em = ? WHERE fatura_id = ?",
                (StatusServico.PAGO.value, agora, fatura_id),
            )

            cursor.execute("SELECT id FROM ordens_servico WHERE fatura_id = ?", (fatura_id,))
            itens_ids = [r["id"] for r in cursor.fetchall()]

            return FaturaCobranca(
                id=row["id"],
                numero_nota=row["numero_nota"],
                cliente_id=row["cliente_id"],
                data_emissao=datetime.fromisoformat(row["data_emissao"]).date(),
                referencia_mes=row["referencia_mes"],
                referencia_ano=row["referencia_ano"],
                peso_total_kg=Decimal(row["peso_total_kg"]),
                valor_bruto=Decimal(row["valor_bruto"]),
                desconto_extra=Decimal(row["desconto_extra"]),
                status="PAGA",
                observacoes=row["observacoes"],
                itens_ids=itens_ids,
                criado_em=datetime.fromisoformat(row["criado_em"]),
                pago_em=datetime.fromisoformat(agora),
            )

    def reverter_pagamento_em_lote(
        self, fatura_id: int, motivo: str = "Reversão de pagamento para Em Aberto", empresa_id: int = 1
    ) -> Optional[FaturaCobranca]:
        """Reverte atomicamente a fatura de PAGA para EMITIDA e todas as OSs vinculadas para FEITO."""
        agora = datetime.now().isoformat()
        with self.db_manager.session() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT * FROM faturas_cobranca WHERE id = ? AND empresa_id = ? AND estornado = 0",
                (fatura_id, empresa_id),
            )
            row = cursor.fetchone()
            if not row:
                return None

            cursor.execute(
                "UPDATE faturas_cobranca SET status = 'EMITIDA', pago_em = NULL WHERE id = ? AND empresa_id = ?",
                (fatura_id, empresa_id),
            )
            cursor.execute(
                "UPDATE ordens_servico SET status = ?, atualizado_em = ? WHERE fatura_id = ? AND empresa_id = ? AND estornado = 0",
                (StatusServico.FEITO.value, agora, fatura_id, empresa_id),
            )
            self.db_manager.registrar_auditoria(
                conn, "fatura_cobranca", fatura_id, "REVERSAO_PAGAMENTO", motivo=motivo, empresa_id=empresa_id
            )

            cursor.execute(
                "SELECT id FROM ordens_servico WHERE fatura_id = ? AND empresa_id = ? AND estornado = 0",
                (fatura_id, empresa_id),
            )
            itens_ids = [r["id"] for r in cursor.fetchall()]

            return FaturaCobranca(
                id=row["id"],
                numero_nota=row["numero_nota"],
                cliente_id=row["cliente_id"],
                data_emissao=datetime.fromisoformat(row["data_emissao"]).date(),
                referencia_mes=row["referencia_mes"],
                referencia_ano=row["referencia_ano"],
                peso_total_kg=Decimal(row["peso_total_kg"]),
                valor_bruto=Decimal(row["valor_bruto"]),
                desconto_extra=Decimal(row["desconto_extra"]),
                status="EMITIDA",
                observacoes=row["observacoes"],
                itens_ids=itens_ids,
                criado_em=datetime.fromisoformat(row["criado_em"]),
                pago_em=None,
            )

    def buscar_por_id(self, fatura_id: int, empresa_id: int = 1) -> Optional[Dict[str, Any]]:
        with self.db_manager.session() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT f.*, c.nome AS cliente_nome, c.telefone AS cliente_telefone,
                       c.email AS cliente_email, c.tipo AS cliente_tipo
                FROM faturas_cobranca f
                INNER JOIN clientes c ON f.cliente_id = c.id
                WHERE f.id = ? AND f.empresa_id = ? AND f.estornado = 0
                """,
                (fatura_id, empresa_id),
            )
            row = cursor.fetchone()
            return dict(row) if row else None

    def buscar_itens_da_fatura(self, fatura_id: int, empresa_id: int = 1) -> List[Dict[str, Any]]:
        with self.db_manager.session() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT o.*, s.nome AS servico_nome
                FROM ordens_servico o
                INNER JOIN tipos_servico s ON o.tipo_servico_id = s.id
                WHERE o.fatura_id = ? AND o.empresa_id = ? AND o.estornado = 0
                ORDER BY o.data_entrada ASC, o.id ASC
                """,
                (fatura_id, empresa_id),
            )
            return [dict(r) for r in cursor.fetchall()]

    def listar_todas(self, cliente_id: Optional[int] = None, empresa_id: int = 1) -> List[Dict[str, Any]]:
        query = """
            SELECT f.*, c.nome AS cliente_nome,
                   (SELECT COUNT(*) FROM ordens_servico o WHERE o.fatura_id = f.id AND o.estornado = 0) AS qtd_itens
            FROM faturas_cobranca f
            INNER JOIN clientes c ON f.cliente_id = c.id
            WHERE f.empresa_id = ? AND f.estornado = 0
        """
        params: List[Any] = [empresa_id]
        if cliente_id is not None:
            query += " AND f.cliente_id = ?"
            params.append(cliente_id)
        query += " ORDER BY f.id DESC"

        with self.db_manager.session() as conn:
            cursor = conn.cursor()
            cursor.execute(query, params)
            return [dict(r) for r in cursor.fetchall()]

    def excluir(self, fatura_id: int, motivo: str = "Estorno de nota de cobrança", empresa_id: int = 1) -> bool:
        """REGRA LEGRUG v2: Estorno atômico da fatura (zero DELETE físico) + desvinculação das OSs."""
        agora = datetime.now().isoformat()
        with self.db_manager.session() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "UPDATE ordens_servico SET fatura_id = NULL, atualizado_em = ? WHERE fatura_id = ? AND empresa_id = ?",
                (agora, fatura_id, empresa_id),
            )
            cursor.execute(
                """
                UPDATE faturas_cobranca
                SET status = 'ESTORNADA', estornado = 1, estornado_em = ?, motivo_estorno = ?
                WHERE id = ? AND empresa_id = ? AND estornado = 0
                """,
                (agora, motivo, fatura_id, empresa_id),
            )
            if cursor.rowcount > 0:
                self.db_manager.registrar_auditoria(
                    conn, "fatura_cobranca", fatura_id, "ESTORNO", motivo=motivo, empresa_id=empresa_id
                )
                return True
            return False

    def obter_config_empresa(self) -> Dict[str, str]:
        with self.db_manager.session() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT chave, valor FROM configuracoes_empresa")
            return {row["chave"]: row["valor"] for row in cursor.fetchall()}

    def salvar_config_empresa(self, dados: Dict[str, str]) -> Dict[str, str]:
        with self.db_manager.session() as conn:
            cursor = conn.cursor()
            for chave, valor in dados.items():
                cursor.execute(
                    "INSERT INTO configuracoes_empresa (chave, valor) VALUES (?, ?) "
                    "ON CONFLICT(chave) DO UPDATE SET valor = excluded.valor",
                    (chave, str(valor).strip()),
                )
        return self.obter_config_empresa()
