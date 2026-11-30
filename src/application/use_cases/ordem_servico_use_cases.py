"""Casos de uso para Gestão Operacional de Ordens de Serviço."""
from datetime import date
from decimal import Decimal
from typing import Any, Dict, List, Optional
from src.application.dtos.ordem_servico_dto import (
    AtualizarOrdemServicoDTO,
    CriarOrdemServicoDTO,
    OrdemServicoOutputDTO,
)
from src.domain.enums.status_servico import StatusServico
from src.domain.models.ordem_servico import OrdemServico
from src.domain.repositories.cliente_repository import ClienteRepository
from src.domain.repositories.ordem_servico_repository import OrdemServicoRepository
from src.domain.repositories.tipo_servico_repository import TipoServicoRepository

class GerenciarOrdensServicoUseCase:
    """Orquestrador do ciclo de vida das ordens de serviço."""

    def __init__(
        self,
        ordem_repo: OrdemServicoRepository,
        cliente_repo: ClienteRepository,
        servico_repo: TipoServicoRepository,
    ) -> None:
        self.ordem_repo = ordem_repo
        self.cliente_repo = cliente_repo
        self.servico_repo = servico_repo

    def criar(self, dto: CriarOrdemServicoDTO) -> OrdemServicoOutputDTO:
        cliente = self.cliente_repo.buscar_por_id(dto.cliente_id)
        if not cliente:
            raise ValueError(f"Cliente com ID {dto.cliente_id} não encontrado.")

        servico = self.servico_repo.buscar_por_id(dto.tipo_servico_id)
        if not servico:
            raise ValueError(f"Serviço com ID {dto.tipo_servico_id} não encontrado.")

        # REGRA ARQUITETURAL INVIOLÁVEL: O preço é congelado no momento da entrada
        preco_congelado = servico.preco_kg_verde
        peso_verde = Decimal(str(dto.peso_kg_verde))
        desconto_valor = self._resolver_desconto(peso_verde, preco_congelado, dto.desconto, dto.desconto_percentual)

        ordem = OrdemServico(
            cliente_id=dto.cliente_id,
            tipo_servico_id=dto.tipo_servico_id,
            peso_kg_verde=peso_verde,
            preco_unitario_congelado=preco_congelado,
            data_entrada=date.fromisoformat(dto.data_entrada),
            desconto=desconto_valor,
            status=StatusServico.PARA_FAZER,
            observacoes=dto.observacoes.strip() if dto.observacoes else None,
            peso_torrado_kg=Decimal(str(dto.peso_torrado_kg)) if dto.peso_torrado_kg is not None else None,
        )

        salvo = self.ordem_repo.salvar(ordem)
        return self._formatar_output(
            salvo, cliente_nome=cliente.nome, cliente_tipo=cliente.tipo.value, servico_nome=servico.nome
        )

    def atualizar(self, dto: AtualizarOrdemServicoDTO) -> Optional[OrdemServicoOutputDTO]:
        """Edita uma OS existente preservando o preço congelado se o tipo de serviço não mudar."""
        existente = self.ordem_repo.buscar_por_id(dto.id)
        if not existente:
            return None

        cliente = self.cliente_repo.buscar_por_id(dto.cliente_id)
        if not cliente:
            raise ValueError(f"Cliente com ID {dto.cliente_id} não encontrado.")

        servico = self.servico_repo.buscar_por_id(dto.tipo_servico_id)
        if not servico:
            raise ValueError(f"Serviço com ID {dto.tipo_servico_id} não encontrado.")

        # REGRA #2: Preserva preço congelado se o tipo de serviço continuar o mesmo
        preco_unitario = (
            existente.preco_unitario_congelado
            if dto.tipo_servico_id == existente.tipo_servico_id
            else servico.preco_kg_verde
        )
        peso_verde = Decimal(str(dto.peso_kg_verde))
        desconto_valor = self._resolver_desconto(peso_verde, preco_unitario, dto.desconto, dto.desconto_percentual)

        atualizada = OrdemServico(
            id=existente.id,
            cliente_id=dto.cliente_id,
            tipo_servico_id=dto.tipo_servico_id,
            peso_kg_verde=peso_verde,
            preco_unitario_congelado=preco_unitario,
            data_entrada=date.fromisoformat(dto.data_entrada),
            desconto=desconto_valor,
            status=existente.status,
            observacoes=dto.observacoes.strip() if dto.observacoes else None,
            peso_torrado_kg=existente.peso_torrado_kg,
            fatura_id=existente.fatura_id,
            criado_em=existente.criado_em,
        )
        salva = self.ordem_repo.salvar(atualizada)
        return self._formatar_output(
            salva, cliente_nome=cliente.nome, cliente_tipo=cliente.tipo.value, servico_nome=servico.nome
        )

    @staticmethod
    def _resolver_desconto(
        peso_kg_verde: Decimal,
        preco_unitario: Decimal,
        desconto_reais: Decimal,
        desconto_percentual: Optional[Decimal],
    ) -> Decimal:
        if desconto_percentual is not None:
            pct = Decimal(str(desconto_percentual))
            if pct < Decimal("0.00") or pct > Decimal("100.00"):
                raise ValueError("O desconto em porcentagem deve estar entre 0% e 100%.")
            bruto = (peso_kg_verde * preco_unitario).quantize(Decimal("0.01"))
            return ((bruto * pct) / Decimal("100")).quantize(Decimal("0.01"))
        return Decimal(str(desconto_reais)).quantize(Decimal("0.01"))

    def listar(
        self,
        mes: Optional[int] = None,
        ano: Optional[int] = None,
        cliente_id: Optional[int] = None,
        status: Optional[str] = None,
    ) -> List[OrdemServicoOutputDTO]:
        status_enum = StatusServico(status) if status else None
        linhas = self.ordem_repo.listar_com_detalhes(mes=mes, ano=ano, cliente_id=cliente_id, status=status_enum)

        resultados = []
        for r in linhas:
            peso = Decimal(r["peso_kg_verde"])
            preco = Decimal(r["preco_unitario_congelado"])
            desc = Decimal(r["desconto"])
            bruto = peso * preco
            total = max(Decimal("0.00"), bruto - desc)
            st = StatusServico(r["status"])
            dt_obj = date.fromisoformat(r["data_entrada"])
            pt_raw = r.get("peso_torrado_kg")
            pt_dec = Decimal(pt_raw) if pt_raw is not None else None
            quebra_str = None
            pt_fmt = None
            if pt_dec is not None and peso > Decimal("0.00"):
                quebra_dec = (((peso - pt_dec) / peso) * Decimal("100")).quantize(Decimal("0.01"))
                quebra_str = f"{quebra_dec:.2f}%".replace(".", ",")
                pt_fmt = f"{pt_dec:.2f} kg".replace(".", ",")

            dto = OrdemServicoOutputDTO(
                id=r["id"],
                cliente_id=r["cliente_id"],
                cliente_nome=r["cliente_nome"],
                cliente_tipo=r["cliente_tipo"],
                tipo_servico_id=r["tipo_servico_id"],
                servico_nome=r["servico_nome"],
                peso_kg_verde=str(peso),
                peso_formatado=f"{peso:.2f} kg".replace(".", ","),
                preco_unitario=str(preco),
                preco_unitario_formatado=f"R$ {preco:.2f}".replace(".", ","),
                data_entrada=r["data_entrada"],
                data_entrada_formatada=dt_obj.strftime("%d/%m/%Y"),
                desconto=str(desc),
                desconto_formatado=f"R$ {desc:.2f}".replace(".", ","),
                valor_bruto=str(bruto),
                valor_bruto_formatado=f"R$ {bruto:.2f}".replace(".", ","),
                valor_total=str(total),
                valor_total_formatado=f"R$ {total:.2f}".replace(".", ","),
                status=st.value,
                status_label=st.label,
                observacoes=r["observacoes"],
                peso_torrado_kg=str(pt_dec) if pt_dec is not None else None,
                peso_torrado_formatado=pt_fmt,
                quebra_percentual=quebra_str,
            )
            resultados.append(dto)
        return resultados

    def alternar_status(self, ordem_id: int, novo_status_str: str) -> Optional[OrdemServicoOutputDTO]:
        novo_status = StatusServico(novo_status_str)
        atualizada = self.ordem_repo.atualizar_status(ordem_id, novo_status)
        if not atualizada:
            return None

        cliente = self.cliente_repo.buscar_por_id(atualizada.cliente_id)
        servico = self.servico_repo.buscar_por_id(atualizada.tipo_servico_id)
        return self._formatar_output(
            atualizada,
            cliente_nome=cliente.nome if cliente else "",
            cliente_tipo=cliente.tipo.value if cliente else "",
            servico_nome=servico.nome if servico else "",
        )

    def excluir(self, ordem_id: int, motivo: str = "Estorno operacional") -> bool:
        return self.ordem_repo.excluir(ordem_id, motivo=motivo)

    def excluir_em_lote(self, ordem_ids: List[int], motivo: str = "Estorno em lote") -> int:
        if not ordem_ids:
            raise ValueError("Selecione pelo menos um serviço para excluir.")
        return self.ordem_repo.excluir_em_lote(ordem_ids, motivo=motivo)

    def atualizar_rendimento(
        self, ordem_id: int, peso_torrado_kg: Optional[Decimal]
    ) -> Optional[OrdemServicoOutputDTO]:
        """Registra ou limpa o peso pós-torra opcional de uma OS (não altera cobrança)."""
        existente = self.ordem_repo.buscar_por_id(ordem_id)
        if not existente:
            return None
        if peso_torrado_kg is not None:
            if peso_torrado_kg <= Decimal("0.00"):
                raise ValueError("O peso pós-torra deve ser maior que zero.")
            if peso_torrado_kg > existente.peso_kg_verde:
                raise ValueError("O peso pós-torra não pode ser maior que o peso de café verde.")

        atualizada = self.ordem_repo.atualizar_rendimento(ordem_id, peso_torrado_kg)
        if not atualizada:
            return None

        cliente = self.cliente_repo.buscar_por_id(atualizada.cliente_id)
        servico = self.servico_repo.buscar_por_id(atualizada.tipo_servico_id)
        return self._formatar_output(
            atualizada,
            cliente_nome=cliente.nome if cliente else "",
            cliente_tipo=cliente.tipo.value if cliente else "",
            servico_nome=servico.nome if servico else "",
        )

    @staticmethod
    def _formatar_output(
        ordem: OrdemServico, cliente_nome: str, cliente_tipo: str, servico_nome: str
    ) -> OrdemServicoOutputDTO:
        quebra = ordem.quebra_percentual
        return OrdemServicoOutputDTO(
            id=ordem.id or 0,
            cliente_id=ordem.cliente_id,
            cliente_nome=cliente_nome,
            cliente_tipo=cliente_tipo,
            tipo_servico_id=ordem.tipo_servico_id,
            servico_nome=servico_nome,
            peso_kg_verde=str(ordem.peso_kg_verde),
            peso_formatado=f"{ordem.peso_kg_verde:.2f} kg".replace(".", ","),
            preco_unitario=str(ordem.preco_unitario_congelado),
            preco_unitario_formatado=f"R$ {ordem.preco_unitario_congelado:.2f}".replace(".", ","),
            data_entrada=ordem.data_entrada.isoformat(),
            data_entrada_formatada=ordem.data_entrada.strftime("%d/%m/%Y"),
            desconto=str(ordem.desconto),
            desconto_formatado=f"R$ {ordem.desconto:.2f}".replace(".", ","),
            valor_bruto=str(ordem.valor_bruto),
            valor_bruto_formatado=f"R$ {ordem.valor_bruto:.2f}".replace(".", ","),
            valor_total=str(ordem.valor_total),
            valor_total_formatado=f"R$ {ordem.valor_total:.2f}".replace(".", ","),
            status=ordem.status.value,
            status_label=ordem.status.label,
            observacoes=ordem.observacoes,
            peso_torrado_kg=str(ordem.peso_torrado_kg) if ordem.peso_torrado_kg is not None else None,
            peso_torrado_formatado=f"{ordem.peso_torrado_kg:.2f} kg".replace(".", ",") if ordem.peso_torrado_kg is not None else None,
            quebra_percentual=f"{quebra:.2f}%".replace(".", ",") if quebra is not None else None,
        )
