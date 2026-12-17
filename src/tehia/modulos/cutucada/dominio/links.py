"""Links ``wa.me`` da cutucada: quem envia é sempre a própria pessoa."""

from urllib.parse import quote


def share_link(message: str) -> str:
    """Abre o WhatsApp de quem convida para escolher o contato, com o texto pronto."""
    return f"https://wa.me/?text={quote(message, safe='')}"


def entry_link(tehia_number: str, code: str) -> str:
    """Abre a conversa do amigo com a Tehia já com ``ENTRAR <codigo>`` escrito."""
    command = f"ENTRAR {code}"
    return f"https://wa.me/{tehia_number}?text={quote(command, safe='')}"
