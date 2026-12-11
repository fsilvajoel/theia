from dataclasses import dataclass
from typing import Generic, TypeVar

T = TypeVar("T")
E = TypeVar("E")


@dataclass(frozen=True, slots=True)
class Ok(Generic[T]):
    valor: T


@dataclass(frozen=True, slots=True)
class Err(Generic[E]):
    erro: E


Resultado = Ok[T] | Err[E]
