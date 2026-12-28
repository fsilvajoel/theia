# Spec Delta

## Purpose

Abrir a Tehia pela tela do celular, sem guardar nada pessoal no aparelho.

## ADDED Requirements

### Requirement: Instalação
O portal SHALL publicar manifesto com abertura em janela própria e ícones de 192 e 512 px, inclusive um adaptável. O convite para instalar MUST ser dispensável e MUST NOT aparecer a quem já abriu instalado ou dispensou.

#### Scenario: Navegador com pedido de instalação
- **WHEN** o navegador oferece instalar
- **THEN** o Início mostra o botão "Instalar"

#### Scenario: iPhone
- **WHEN** o aparelho é iPhone ou iPad e não há pedido do navegador
- **THEN** o convite ensina "Adicionar à Tela de Início"

#### Scenario: Dispensado
- **WHEN** a pessoa toca em "Agora não"
- **THEN** o convite não volta naquele navegador

### Requirement: Sem internet
O service worker SHALL guardar apenas a página de sem internet e MUST NOT guardar resposta de `/api` nem página com dados. Sem rede, o portal MUST avisar que mudanças não são salvas.

#### Scenario: Abrir sem rede
- **WHEN** a pessoa abre uma página sem internet
- **THEN** vê a página "Sem internet"

#### Scenario: Rede cai com a tela aberta
- **WHEN** o aparelho fica sem conexão
- **THEN** aparece o aviso "Sem internet. O que mudar agora não é salvo."
