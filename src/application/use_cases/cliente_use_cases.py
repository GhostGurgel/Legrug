"""Casos de uso para Gestão de Clientes."""
from typing import List, Optional

from src.application.dtos.cliente_dto import (
    AtualizarClienteDTO,
    ClienteOutputDTO,
    CriarClienteDTO,
)
from src.domain.enums.tipo_cliente import TipoCliente
from src.domain.models.cliente import Cliente
from src.domain.repositories.cliente_repository import ClienteRepository


class GerenciarClientesUseCase:
    """Orquestrador de operações sobre clientes."""

    def __init__(self, cliente_repo: ClienteRepository) -> None:
        self.cliente_repo = cliente_repo

    def criar(self, dto: CriarClienteDTO) -> ClienteOutputDTO:
        nome_limpo = dto.nome.strip()
        existente = self.cliente_repo.buscar_por_nome(nome_limpo)
        if existente:
            if existente.ativo:
                raise ValueError(f"Já existe um cliente cadastrado com o nome '{nome_limpo}'.")
            existente.ativo = True
            existente.tipo = TipoCliente(dto.tipo)
            if dto.telefone:
                existente.telefone = dto.telefone.strip()
            if dto.email:
                existente.email = dto.email.strip()
            if dto.observacoes:
                existente.observacoes = dto.observacoes.strip()
            salvo = self.cliente_repo.salvar(existente)
            return self._para_dto(salvo)

        cliente = Cliente(
            nome=nome_limpo,
            tipo=TipoCliente(dto.tipo),
            telefone=dto.telefone.strip() if dto.telefone else None,
            email=dto.email.strip() if dto.email else None,
            observacoes=dto.observacoes.strip() if dto.observacoes else None,
        )
        salvo = self.cliente_repo.salvar(cliente)
        return self._para_dto(salvo)

    def atualizar(self, dto: AtualizarClienteDTO) -> ClienteOutputDTO:
        cliente = self.cliente_repo.buscar_por_id(dto.id)
        if not cliente:
            raise ValueError(f"Cliente com ID {dto.id} não encontrado.")

        nome_limpo = dto.nome.strip()
        existente = self.cliente_repo.buscar_por_nome(nome_limpo)
        if existente and existente.id != dto.id:
            raise ValueError(f"O nome '{nome_limpo}' já está em uso por outro cliente.")

        cliente.nome = nome_limpo
        cliente.tipo = TipoCliente(dto.tipo)
        cliente.telefone = dto.telefone.strip() if dto.telefone else None
        cliente.email = dto.email.strip() if dto.email else None
        cliente.observacoes = dto.observacoes.strip() if dto.observacoes else None
        cliente.ativo = dto.ativo

        salvo = self.cliente_repo.salvar(cliente)
        return self._para_dto(salvo)

    def listar(self, apenas_ativos: bool = True) -> List[ClienteOutputDTO]:
        clientes = self.cliente_repo.listar_todos(apenas_ativos=apenas_ativos)
        return [self._para_dto(c) for c in clientes]

    def buscar_por_id(self, cliente_id: int) -> Optional[ClienteOutputDTO]:
        cliente = self.cliente_repo.buscar_por_id(cliente_id)
        return self._para_dto(cliente) if cliente else None

    def pesquisar(self, termo: str) -> List[ClienteOutputDTO]:
        clientes = self.cliente_repo.pesquisar(termo)
        return [self._para_dto(c) for c in clientes]

    def excluir(self, cliente_id: int, motivo: str = "Desativação de cliente") -> bool:
        return self.cliente_repo.excluir(cliente_id, motivo=motivo)

    @staticmethod
    def _para_dto(cliente: Cliente) -> ClienteOutputDTO:
        return ClienteOutputDTO(
            id=cliente.id or 0,
            nome=cliente.nome,
            tipo=cliente.tipo.value,
            tipo_label=cliente.tipo.label,
            telefone=cliente.telefone,
            email=cliente.email,
            observacoes=cliente.observacoes,
            ativo=cliente.ativo,
            criado_em=cliente.criado_em.strftime("%d/%m/%Y") if cliente.criado_em else None,
        )
