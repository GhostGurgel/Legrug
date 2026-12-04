"""DTOs para entrada e saída de dados de Cliente."""
from dataclasses import dataclass
from typing import Optional


@dataclass
class CriarClienteDTO:
    nome: str
    tipo: str = "AVULSO"
    telefone: Optional[str] = None
    email: Optional[str] = None
    observacoes: Optional[str] = None

@dataclass
class AtualizarClienteDTO:
    id: int
    nome: str
    tipo: str
    telefone: Optional[str] = None
    email: Optional[str] = None
    observacoes: Optional[str] = None
    ativo: bool = True

@dataclass
class ClienteOutputDTO:
    id: int
    nome: str
    tipo: str
    tipo_label: str
    telefone: Optional[str]
    email: Optional[str]
    observacoes: Optional[str]
    ativo: bool
    criado_em: Optional[str]
