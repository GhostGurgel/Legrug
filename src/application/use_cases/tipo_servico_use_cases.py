"""Casos de uso para Tabela de Preços de Serviços."""
from decimal import Decimal
from typing import List, Optional

from src.application.dtos.tipo_servico_dto import (
    AtualizarTipoServicoDTO,
    CriarTipoServicoDTO,
    TipoServicoOutputDTO,
)
from src.domain.models.tipo_servico import TipoServico
from src.domain.repositories.tipo_servico_repository import TipoServicoRepository


class GerenciarTabelaPrecosUseCase:
    """Orquestrador de serviços e precificação por kg verde."""

    def __init__(self, tipo_servico_repo: TipoServicoRepository) -> None:
        self.tipo_servico_repo = tipo_servico_repo

    def criar(self, dto: CriarTipoServicoDTO) -> TipoServicoOutputDTO:
        nome_limpo = dto.nome.strip()
        existente = self.tipo_servico_repo.buscar_por_nome(nome_limpo)
        if existente:
            if existente.ativo:
                raise ValueError(f"O serviço '{nome_limpo}' já existe na tabela de preços.")
            existente.preco_kg_verde = Decimal(str(dto.preco_kg_verde))
            existente.descricao = dto.descricao.strip() if dto.descricao else None
            existente.ativo = True
            salvo = self.tipo_servico_repo.salvar(existente)
            return self._para_dto(salvo)

        servico = TipoServico(
            nome=nome_limpo,
            preco_kg_verde=Decimal(str(dto.preco_kg_verde)),
            descricao=dto.descricao.strip() if dto.descricao else None,
        )
        salvo = self.tipo_servico_repo.salvar(servico)
        return self._para_dto(salvo)

    def atualizar(self, dto: AtualizarTipoServicoDTO) -> TipoServicoOutputDTO:
        servico = self.tipo_servico_repo.buscar_por_id(dto.id)
        if not servico:
            raise ValueError(f"Serviço com ID {dto.id} não encontrado.")

        nome_limpo = dto.nome.strip()
        existente = self.tipo_servico_repo.buscar_por_nome(nome_limpo)
        if existente and existente.id != dto.id:
            raise ValueError(f"O nome '{nome_limpo}' já está cadastrado em outro serviço.")

        servico.nome = nome_limpo
        servico.preco_kg_verde = Decimal(str(dto.preco_kg_verde))
        servico.descricao = dto.descricao.strip() if dto.descricao else None
        servico.ativo = dto.ativo

        salvo = self.tipo_servico_repo.salvar(servico)
        return self._para_dto(salvo)

    def listar(self, apenas_ativos: bool = True) -> List[TipoServicoOutputDTO]:
        servicos = self.tipo_servico_repo.listar_todos(apenas_ativos=apenas_ativos)
        return [self._para_dto(s) for s in servicos]

    def buscar_por_id(self, servico_id: int) -> Optional[TipoServicoOutputDTO]:
        servico = self.tipo_servico_repo.buscar_por_id(servico_id)
        return self._para_dto(servico) if servico else None

    def excluir(self, servico_id: int, motivo: str = "Desativação na tabela de preços") -> bool:
        return self.tipo_servico_repo.excluir(servico_id, motivo=motivo)

    @staticmethod
    def _para_dto(servico: TipoServico) -> TipoServicoOutputDTO:
        preco = servico.preco_kg_verde
        return TipoServicoOutputDTO(
            id=servico.id or 0,
            nome=servico.nome,
            preco_kg_verde=str(preco),
            preco_formatado=f"R$ {preco:.2f}".replace(".", ","),
            descricao=servico.descricao,
            ativo=servico.ativo,
        )
