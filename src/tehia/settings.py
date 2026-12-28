from typing import Self
from urllib.parse import urlsplit

from pydantic import Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_MUSE_SECRET_MIN_LENGTH = 32
_WEB_SECRET_MIN_LENGTH = 32
_LOCAL_HOSTS = frozenset({"localhost", "127.0.0.1"})
_TEST_PASSWORD_MIN_LENGTH = 8


def _is_safe_base_url(url: str) -> bool:
    try:
        parts = urlsplit(url.strip())
        host = parts.hostname
        _ = parts.port  # porta inválida levanta ValueError
    except ValueError:
        return False
    if not host or parts.username or parts.password:
        return False
    if parts.path not in ("", "/") or parts.query or parts.fragment:
        return False
    return parts.scheme == "https" or (parts.scheme == "http" and host in _LOCAL_HOSTS)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        env_ignore_empty=True,  # o Coolify cria variáveis vazias
        extra="ignore",
        hide_input_in_errors=True,  # erro de configuração nunca mostra valores
    )

    DATABASE_URL: str
    # Teto do pool do SQLAlchemy em cada processo (API e worker).
    BANCO_POOL_TAMANHO: int = Field(default=2, ge=1)
    BANCO_POOL_EXCEDENTE: int = Field(default=1, ge=0)
    EVOLUTION_API_KEY: SecretStr
    EVOLUTION_URL: str = "http://evolution:8080"
    EVOLUTION_INSTANCE: str = "tehia"
    EVOLUTION_AUDIO_MAX_BYTES: int = Field(default=16 * 1024 * 1024, gt=0)
    WEBHOOK_APIKEY: SecretStr
    # Apaga as cópias de mensagens no banco da Evolution (por prazo e no APAGAR). Desligada
    # até o dono ativar; a API também lê, para o APAGAR da web.
    EVOLUTION_LIMPEZA_ATIVA: bool = False
    # Só o worker usa. Prazo em dias (1 a 365); vazio ou inválido não apaga por idade.
    EVOLUTION_RETENCAO_DIAS: str = ""
    EVOLUTION_DB_URL: SecretStr | None = None
    CHAVE_MESTRA: SecretStr
    ECO_DESTINO_TESTE: str = ""
    # Vigia externo (opcional). As URLs carregam token: são segredo.
    HEARTBEAT_URL: SecretStr | None = None
    MONITOR_WHATSAPP_URL: SecretStr | None = None
    MONITOR_LEMBRETES_URL: SecretStr | None = None
    MONITOR_IA_URL: SecretStr | None = None
    OPENROUTER_API_KEY: SecretStr | None = None
    GROQ_API_KEY: SecretStr | None = None
    # Token Bearer da API administrativa (/admin/*). Ausente: as rotas nem são montadas.
    ADMIN_API_TOKEN: SecretStr | None = None
    # Área administrativa do portal: e-mails das contas (separados por vírgula) e segredo
    # TOTP em base32. Sem os dois, ou sem WEB_ATIVA, telas e rotas respondem 404.
    ADMIN_WEB_EMAILS: SecretStr | None = None
    ADMIN_TOTP_SECRET: SecretStr | None = None
    ECO_ATIVO: bool = False
    ENQUETE_ATIVA: bool = False
    ROTEAMENTO_IA_ATIVO: bool = False
    # IA que interpreta a conversa no WhatsApp. Só para os números da lista, separados por
    # vírgula (``*`` libera todos); lista vazia não libera ninguém.
    CONVERSA_IA_ATIVA: bool = False
    CONVERSA_IA_NUMEROS: str = ""
    CONVERSA_IA_LIMITE_DIARIO: int = 60
    BATERIA_ATIVA: bool = False
    BATERIA_ENCERRAMENTO: str = ""
    FECHAMENTO_ATIVO: bool = False
    NUMERO_OPERADOR: str = ""
    CUTUCADA_ATIVA: bool = False
    CARDS_ATIVOS: bool = False
    NUMERO_TEHIA: str = ""
    GUILDAS_ATIVAS: bool = False
    GUILDAS_BLOQUEIO_DIA8: bool = True
    URL_PUBLICA: str = ""
    # Um jogo só: WhatsApp e Muse falam de dias ativos e sequência; pontos, meta, peso,
    # guildas e cards ficam como desligados. Nada é apagado; desligar volta ao anterior.
    JOGO_UNICO_ATIVO: bool = False
    META_DIARIA_ATIVA: bool = False
    """Meta de pontos por dia, opcional; só vale com o jogo único."""
    CAPTURA_IA_LIMITE_DIARIO: int = 20
    LEMBRETE_INTERVALO_REDUZIDO_MINUTOS: int | None = Field(default=None, ge=31)
    LEMBRETE_ESPACAMENTO_RECUPERACAO_MINUTOS: int | None = Field(default=None, ge=1, le=120)
    DEMO_ATIVA: bool = False
    # Expõe /docs, /redoc e /openapi.json. Desligado por padrão: ligar só em desenvolvimento.
    DOCS_ATIVOS: bool = False
    ESPACAMENTO_ENVIOS_SEGUNDOS: float = Field(default=2.0)
    # "Digitando..." antes de cada envio do worker (o canal não é oficial: zerar arrisca
    # bloqueio do número). Sorteado entre o mínimo e o máximo.
    ATRASO_DIGITACAO_MIN_SEGUNDOS: float = Field(default=1.0, ge=0, le=30)
    ATRASO_DIGITACAO_MAX_SEGUNDOS: float = Field(default=2.0, ge=0, le=30)
    # Conector do Muse. Desligado: as demais variáveis MUSE_* são ignoradas.
    MUSE_ATIVO: bool = False
    MUSE_URL_BASE: str = ""
    MUSE_SEGREDO: SecretStr | None = None
    MUSE_OAUTH_CLIENT_ID: str = ""
    MUSE_OAUTH_CLIENT_SECRET: SecretStr | None = None
    MUSE_OAUTH_REDIRECT_URIS: str = ""
    # API web e conta por e-mail. Desligada: as demais WEB_*, SMTP_* e o remetente são ignorados.
    WEB_ATIVA: bool = False
    WEB_URL_BASE: str = ""
    WEB_SEGREDO: SecretStr | None = None
    # Cabeçalho com o IP real, que a borda sobrescreve (ex.: CF-Connecting-IP).
    # Vazio: sem limite por IP.
    WEB_CABECALHO_IP: str = ""
    SMTP_HOST: str = ""
    SMTP_PORTA: int = 587
    SMTP_USUARIO: str = ""
    SMTP_SENHA: SecretStr | None = None
    SMTP_TLS: bool = True
    EMAIL_REMETENTE: str = ""
    # Entrada provisória por e-mail e senha, para uma conta só. Com as duas preenchidas,
    # WEB_ATIVA não exige SMTP.
    LOGIN_FIXO_EMAIL: SecretStr | None = None
    LOGIN_FIXO_SENHA: SecretStr | None = None
    # Contas de teste com senha própria, além da de cima: ``email:senha`` separadas por vírgula
    # (a senha não pode ter vírgula e precisa de 8 caracteres). Vazia: nenhuma.
    LOGIN_CONTAS_TESTE: SecretStr | None = None
    # Desafios em grupo; exige WEB_ATIVA.
    DESAFIOS_ATIVOS: bool = False
    # Sessões de 25 minutos e aviso de sessão; exige DESAFIOS_ATIVOS.
    SALAS_ATIVAS: bool = False
    # Cartão da retrospectiva do desafio; exige DESAFIOS_ATIVOS. O site é o texto do rodapé.
    RETROSPECTIVA_ATIVA: bool = False
    RETROSPECTIVA_SITE: str = ""
    # Ligar o WhatsApp à conta da web e juntar contas; exige WEB_ATIVA.
    LIGAR_WHATSAPP_ATIVO: bool = False
    # Horário na tarefa da web e avisos dela no WhatsApp; exige LIGAR_WHATSAPP_ATIVO.
    AVISOS_WEB_ATIVOS: bool = False
    # Pix do desafio pago; exige DESAFIOS_ATIVOS e as três variáveis do Mercado Pago.
    # Desligada com credenciais: os avisos e a conferência das cobranças abertas continuam.
    COBRANCA_ATIVA: bool = False
    MERCADO_PAGO_TOKEN: SecretStr | None = None
    MERCADO_PAGO_SEGREDO_AVISO: SecretStr | None = None
    MERCADO_PAGO_URL_AVISO: str = ""

    @property
    def typing_delay(self) -> tuple[float, float]:
        """Faixa, em segundos, do atraso de digitação."""
        return (self.ATRASO_DIGITACAO_MIN_SEGUNDOS, self.ATRASO_DIGITACAO_MAX_SEGUNDOS)

    @property
    def fixed_login_active(self) -> bool:
        """E-mail e senha da entrada provisória preenchidos."""
        email, password = self.LOGIN_FIXO_EMAIL, self.LOGIN_FIXO_SENHA
        return bool(
            email is not None
            and email.get_secret_value().strip()
            and password is not None
            and password.get_secret_value()
        )

    @property
    def listed_test_accounts(self) -> list[str]:
        """Itens preenchidos de ``LOGIN_CONTAS_TESTE``, válidos ou não."""
        if self.LOGIN_CONTAS_TESTE is None:
            return []
        raw = self.LOGIN_CONTAS_TESTE.get_secret_value()
        return [item.strip() for item in raw.split(",") if item.strip()]

    @property
    def test_accounts(self) -> tuple[tuple[str, SecretStr], ...]:
        """Contas de teste válidas, com o e-mail em minúsculas.

        Item inválido, e-mail repetido e o e-mail da entrada provisória ficam de fora: configuração
        errada de teste não pode impedir a API e o worker (e o bot) de subir.
        """
        taken: set[str] = set()
        if self.fixed_login_active and self.LOGIN_FIXO_EMAIL is not None:
            taken.add(self.LOGIN_FIXO_EMAIL.get_secret_value().strip().lower())
        accounts: list[tuple[str, SecretStr]] = []
        for item in self.listed_test_accounts:
            typed_email, _, password = item.partition(":")
            email = typed_email.strip().lower()
            local, _, domain = email.partition("@")
            if not local or "." not in domain or "@" in domain or email in taken:
                continue
            if any(c.isspace() for c in email) or len(password) < _TEST_PASSWORD_MIN_LENGTH:
                continue
            taken.add(email)
            accounts.append((email, SecretStr(password)))
        return tuple(accounts)

    @property
    def password_login_active(self) -> bool:
        """Há ao menos uma conta que entra por senha."""
        return self.fixed_login_active or bool(self.test_accounts)

    @property
    def email_delivery_active(self) -> bool:
        """Há SMTP e remetente para enviar e-mail."""
        return bool(self.SMTP_HOST.strip() and self.EMAIL_REMETENTE.strip())

    @model_validator(mode="after")
    def _check_typing_delay(self) -> Self:
        if self.ATRASO_DIGITACAO_MIN_SEGUNDOS > self.ATRASO_DIGITACAO_MAX_SEGUNDOS:
            raise ValueError("ATRASO_DIGITACAO_MIN_SEGUNDOS: maior que o máximo")
        return self

    @model_validator(mode="after")
    def _check_charging(self) -> Self:
        """Com a cobrança ligada, exige os desafios e o provedor. Só nomeia a variável."""
        if not self.COBRANCA_ATIVA:
            return self
        if not self.DESAFIOS_ATIVOS:
            raise ValueError("COBRANCA_ATIVA: exige DESAFIOS_ATIVOS=true")
        if self.MERCADO_PAGO_TOKEN is None:
            raise ValueError("MERCADO_PAGO_TOKEN: obrigatório com COBRANCA_ATIVA=true")
        if self.MERCADO_PAGO_SEGREDO_AVISO is None:
            raise ValueError("MERCADO_PAGO_SEGREDO_AVISO: obrigatório com COBRANCA_ATIVA=true")
        if not self.MERCADO_PAGO_URL_AVISO.strip():
            raise ValueError("MERCADO_PAGO_URL_AVISO: obrigatório com COBRANCA_ATIVA=true")
        return self

    @model_validator(mode="after")
    def _check_muse(self) -> Self:
        """Com a flag ligada, recusa subir sem URL segura ou segredo. Só nomeia a variável."""
        if not self.MUSE_ATIVO:
            return self
        if not _is_safe_base_url(self.MUSE_URL_BASE):
            raise ValueError("MUSE_URL_BASE: use https://dominio, sem caminho (http só local)")
        secret = self.MUSE_SEGREDO.get_secret_value() if self.MUSE_SEGREDO is not None else ""
        if len(secret) < _MUSE_SECRET_MIN_LENGTH:
            raise ValueError("MUSE_SEGREDO: obrigatório, com 32 caracteres ou mais")
        return self

    @model_validator(mode="after")
    def _check_web(self) -> Self:
        """Com a web ligada, exige URL, segredo e um meio de entrar. Só nomeia a variável."""
        if self.DESAFIOS_ATIVOS and not self.WEB_ATIVA:
            raise ValueError("DESAFIOS_ATIVOS: exige WEB_ATIVA=true")
        if self.SALAS_ATIVAS and not self.DESAFIOS_ATIVOS:
            raise ValueError("SALAS_ATIVAS: exige DESAFIOS_ATIVOS=true")
        if self.RETROSPECTIVA_ATIVA and not self.DESAFIOS_ATIVOS:
            raise ValueError("RETROSPECTIVA_ATIVA: exige DESAFIOS_ATIVOS=true")
        if self.LIGAR_WHATSAPP_ATIVO and not self.WEB_ATIVA:
            raise ValueError("LIGAR_WHATSAPP_ATIVO: exige WEB_ATIVA=true")
        if self.AVISOS_WEB_ATIVOS and not self.LIGAR_WHATSAPP_ATIVO:
            raise ValueError("AVISOS_WEB_ATIVOS: exige LIGAR_WHATSAPP_ATIVO=true")
        if not self.WEB_ATIVA:
            return self
        if not _is_safe_base_url(self.WEB_URL_BASE):
            raise ValueError("WEB_URL_BASE: use https://dominio, sem caminho (http só local)")
        secret = self.WEB_SEGREDO.get_secret_value() if self.WEB_SEGREDO is not None else ""
        if len(secret) < _WEB_SECRET_MIN_LENGTH:
            raise ValueError("WEB_SEGREDO: obrigatório, com 32 caracteres ou mais")
        if self.password_login_active:
            return self
        if not self.SMTP_HOST.strip():
            raise ValueError("SMTP_HOST: obrigatório com WEB_ATIVA=true")
        if not self.EMAIL_REMETENTE.strip():
            raise ValueError("EMAIL_REMETENTE: obrigatório com WEB_ATIVA=true")
        return self
