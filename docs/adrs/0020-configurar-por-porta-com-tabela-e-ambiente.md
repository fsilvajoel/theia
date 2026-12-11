---
status: proposed
date: 2026-12-11
decision-makers: Joel
---

# Configurar por porta com tabela e ambiente

## Contexto e problema

Até o painel de controle existir (janeiro, ADR 0014), a configuração e as flags (`eco_ativo`, `bateria_ativa`, etc.) precisam ser lidas de algum lugar. Como prover configuração que possa ser alterada sem deploy?

## Fatores de decisão

* Configuração e flags devem poder mudar sem novo deploy.
* Até o painel, variáveis de ambiente ou tabela SQL são suficientes.
* O domínio lê configuração por uma porta, nunca direto das tabelas.

## Opções consideradas

Nenhuma alternativa foi apresentada.

## Resultado da decisão

Opção escolhida: "porta `ConfiguracaoPort`; adaptador lê tabela `configuracoes` (chave, valor JSONB, alterado_em) com cache de 30 s e cai para env; script `python -m tehia.cli config set CHAVE VALOR`", porque permite ligar/desligar flags sem deploy, até o painel de janeiro.

Regras:

* Porta `ConfiguracaoPort` em `shared/portas/configuracao.py`.
* Adaptador em `adaptadores/configuracao/`, lendo a tabela `configuracoes`.
* Cache de 30 s; fallback para variáveis de ambiente.
* Chaves sensíveis em `SecretStr` (pydantic-settings).
* Script CLI para definir chaves: `python -m tehia.cli config set CHAVE VALOR`.

### Consequências

* Bom, porque flags podem ser ligadas/desligadas sem deploy.
* Bom, porque o painel de janeiro só ganha telas, não muda a porta.
* Ruim, porque o cache de 30 s pode demorar a refletir mudanças na tabela.

### Confirmação

Na revisão, conferir se a porta `ConfiguracaoPort` existe, se o adaptador lê a tabela com cache de 30 s e cai para env, e se o script CLI grava e registra `alterado_em`.

## Mais informações

* Painel de controle: [0014-criar-modulo-de-painel-de-controle.md](0014-criar-modulo-de-painel-de-controle.md).
