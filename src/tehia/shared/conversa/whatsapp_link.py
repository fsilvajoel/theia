"""Reconhecer a mensagem ``LIGAR <código>``. Sem I/O."""


def parse_link_command(text: str) -> str | None:
    """Código em maiúsculas se a mensagem inteira é o comando; senão ``None``.

    Aceita ``ligar`` em qualquer caixa e um hífen no meio do código. O código tem 8
    caracteres de ``shared.credenciais.LINK_CODE_ALPHABET``, com ao menos uma letra e um
    dígito: "ligar dentista" e um telefone não são o comando.
    """
    raise NotImplementedError
