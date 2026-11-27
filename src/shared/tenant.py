"""Contexto Multi-Inquilino (Multi-Tenant) do Legrug."""
from dataclasses import dataclass

DEFAULT_EMPRESA_ID = 1


@dataclass(frozen=True)
class TenantContext:
    """Identifica a torrefação ativa na sessão atual (isolamento de dados)."""
    empresa_id: int = DEFAULT_EMPRESA_ID
    usuario: str = "operador_local"

    def __post_init__(self) -> None:
        if self.empresa_id <= 0:
            raise ValueError("empresa_id inválido no TenantContext.")
