# Design

Arquivos prováveis:
- `modulos/usuarios/fluxos/onboarding.py`: novo passo `meta` entre `horario` e a conclusão (`passos` + método `_passo_meta`).
- `modulos/pontuacao/casos_de_uso/meta.py` (`DefinirMetaCasoDeUso`) e `dominio/meta.py` (`ajustar_meta`) para validar e gravar.
- `modulos/conversa/textos/pt_br.toml`: `onboarding.pedir_meta`, `onboarding.meta_invalida`; ajustar `onboarding.concluido`.
- `apps/worker/composicao.py`: injetar a gravação da meta no fluxo.

Abordagem: reaproveitar a validação do fluxo META existente (`modulos/pontuacao/fluxos/meta.py`) sem duplicar regra; o onboarding só chama o caso de uso. Remover qualquer referência a metas de 2027 nos textos de onboarding.
