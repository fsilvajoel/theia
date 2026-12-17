"""HTML da página de ranking: autocontido, sem script, todo texto escapado."""

from collections.abc import Mapping
from html import escape
from typing import Final

from tehia.modulos.conversa.textos.carregador import Textos
from tehia.modulos.guildas.casos_de_uso.guilds import GuildRanking
from tehia.shared.resultado import Err

_STYLE: Final = """
*{box-sizing:border-box;margin:0;padding:0}
body{font-family:system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;background:#14112b;
color:#f4f2ff;min-height:100vh;padding:32px 16px}
main{max-width:480px;margin:0 auto}
h1{font-size:1.9rem;line-height:1.2;overflow-wrap:anywhere}
p.sub{color:#b4addb;margin:6px 0 24px}
ol{list-style:none}
li{display:flex;align-items:center;gap:12px;background:#211c42;border-radius:16px;
padding:14px 16px;margin-bottom:10px}
li:first-child{background:linear-gradient(135deg,#5b45d6,#8b3fc4)}
.pos{width:32px;height:32px;border-radius:50%;background:#ffffff1f;display:flex;
align-items:center;justify-content:center;font-weight:700;flex:none}
.who{flex:1;min-width:0}
.name{font-weight:600;overflow-wrap:anywhere}
.bar{height:6px;border-radius:3px;background:#ffffff1f;margin-top:8px}
.bar i{display:block;height:100%;border-radius:3px;background:#5ee6b0}
.avg{color:#cfc9f0;font-size:.8rem;margin-top:4px}
.days{text-align:center;flex:none;font-size:.75rem;color:#cfc9f0}
.days b{display:block;font-size:1.6rem;color:#fff}
footer{text-align:center;color:#8e87b8;font-size:.85rem;margin-top:28px}
"""


class RankingPage:
    def __init__(self, texts: Textos) -> None:
        self._texts = texts

    def _text(self, key: str, variables: Mapping[str, str] = {}) -> str:
        result = self._texts.renderizar(f"guildas.pagina.{key}", variables)
        if isinstance(result, Err):
            raise RuntimeError(result.erro.codigo)
        return escape(result.valor)

    def ranking(self, ranking: GuildRanking) -> str:
        rows = "".join(
            f'<li><span class="pos">{position}</span><div class="who">'
            f'<div class="name">{escape(entry.nickname)}</div>'
            f'<div class="bar"><i style="width:{entry.percent}%"></i></div>'
            f'<div class="avg">{self._text("media", {"percentual": str(entry.percent)})}</div>'
            f'</div><div class="days"><b>{entry.days_on_goal}</b>'
            f"{self._text('dia' if entry.days_on_goal == 1 else 'dias')}</div></li>"
            for position, entry in enumerate(ranking.entries, start=1)
        )
        title = self._text("titulo", {"nome": ranking.guild.name})
        body = (
            f'<h1>{title}</h1><p class="sub">{self._text("subtitulo")}</p>'
            f"<ol>{rows}</ol><footer>{self._text('rodape')}</footer>"
        )
        return _document(title, body)

    def not_found(self) -> str:
        message = self._text("nao_encontrada")
        return _document(message, f"<h1>{message}</h1>")


def _document(title: str, body: str) -> str:
    return (
        '<!doctype html><html lang="pt-BR"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        '<meta name="robots" content="noindex,nofollow">'
        f"<title>{title}</title><style>{_STYLE}</style></head>"
        f"<body><main>{body}</main></body></html>"
    )
