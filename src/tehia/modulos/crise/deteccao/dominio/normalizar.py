import re
import unicodedata

_NAO_ALFANUMERICO = re.compile(r"[^a-z0-9]+")
_LETRAS_REPETIDAS = re.compile(r"([a-z])\1{2,}")


def normalizar(texto: str) -> str:
    """Normaliza texto para comparação do detector de crise.

    Minúsculas (`casefold`), sem acento (NFD sem marcas combinantes),
    pontuação virando espaço, sequências de 3+ letras iguais colapsadas
    em uma só (`"querooo"` vira `"quero"`, mas `"morrer"` fica `"morrer"`)
    e espaços reduzidos a um só. Termos da lista e texto passam pela
    mesma função.
    """
    decomposto = unicodedata.normalize("NFD", texto.casefold())
    sem_acento = "".join(c for c in decomposto if not unicodedata.combining(c))
    so_letras_e_numeros = _NAO_ALFANUMERICO.sub(" ", sem_acento)
    colapsado = _LETRAS_REPETIDAS.sub(r"\1", so_letras_e_numeros)
    return " ".join(colapsado.split())
