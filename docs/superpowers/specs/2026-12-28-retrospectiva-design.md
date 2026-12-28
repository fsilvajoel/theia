# Retrospectiva do desafio: cartão para compartilhar

Situação: em implementação com as recomendações da última seção, atrás de flag desligada. Contrato: `docs/superpowers/plans/2026-12-28-bora-junto-parte3.md`.
Autoridade: `2026-12-27-bora-junto-design.md`. Se houver conflito, vale aquele desenho.

## 1. Intenção [proposta]

Ao fim do desafio, a pessoa leva para fora uma imagem que diz "fizemos isso juntos" e desperta vontade de chamar a própria turma. O cartão sai do grupo e não volta: tudo nele é tratado como público.

### Objetivos [proposta]

1. Gerar o cartão em um toque, a partir da tela do desafio encerrado.
2. Mostrar o que o grupo somou sem expor ninguém.
3. Cada pessoa escolhe o que é dela no cartão, inclusive se o apelido aparece.
4. Ter a mesma informação em texto.

### Não objetivos [proposta]

- Foto, texto livre, moldura escolhida, vídeo ou animação.
- Postar em rede social pela Tehia, página pública do resultado ou link que abre o grupo.
- Retrospectiva de ano, de várias rodadas ou do Meu espaço.
- Envio do cartão pelo WhatsApp ou pelo Muse nesta primeira versão.

## 2. Abordagens [proposta]

| Abordagem | Prós | Contras |
|---|---|---|
| **A. No servidor (Pillow)** | `modulos/cards` já desenha PNG 1080×1920 com a fonte Nunito; regra de privacidade num só lugar, testável em Python; igual em todo aparelho | Gasta CPU da API; rota nova |
| B. No aparelho (canvas) | Sem custo no servidor; prévia instantânea | Fonte e quebra de linha variam; o portal não tem teste de componente; o servidor teria de mandar ao navegador tudo o que pode entrar |
| C. HTML e captura de tela | Quase nada a construir | Resultado ruim, captura apelidos e placar da tela |

**Recomendada: A.** Gerado a cada pedido, em memória, sem gravar arquivo. O portal só baixa e compartilha.

## 3. O que entra no cartão [proposta]

| Informação | De quem | Entra? |
|---|---|---|
| Assunto, duração e período (dia e mês) | Grupo | Sempre |
| Total de dias ativos do grupo | Grupo | Só com 4 ou mais participantes (mesma regra da tela) |
| "Meta batida" | Grupo | Só se batida, e só quando o total aparece |
| Meus pontos ("marquei 14 de 21 dias") | Pessoal | Só se eu ligar. Vem desligado |
| Meu apelido | Pessoal | Só se eu ligar. Vem desligado |
| Apelido de outra pessoa | Pessoal dela | Só se **ela** ligou "posso aparecer no cartão" neste desafio |
| Pontos, posição ou placar de outra pessoa | Pessoal dela | Nunca |
| Dia ativo individual, inclusive o meu | Pessoal | Nunca |
| Tarefa: texto, assunto, horário, quantidade | Pessoal | Nunca |
| Quem não apareceu, quem saiu, número de participantes | Pessoal | Nunca |
| Link ou QR de convite, id do desafio | Segredo | Nunca |

Detalhes:

- **Título sem o nome de quem criou.** O nome do desafio na tela ("Leitura · Ana · 21 dias") leva o apelido do dono; o cartão usa só "Leitura · 21 dias".
- **Lista de apelidos:** em ordem alfabética, com todos os que autorizaram, tenham marcado ou não. Assim a ausência de um nome não diz nada sobre a participação. Título da lista: "Com" (não "quem concluiu").
- **Sem meta batida:** não há fração nem "faltaram N". A frase é "Juntos somamos N dias ativos". Se o grupo não somou nenhum dia, a frase vira "Nosso desafio de N dias de <assunto>", sem número.
- **Grupo com menos de 4:** "Fizemos 21 dias de Leitura", sem número do grupo.
- Frases prontas e sem gênero. No rodapé, a marca Tehia e o endereço do site, sem caminho.

```
┌──────────────────────────────┐
│            tehia             │
│     Leitura · 21 dias        │
│      03/02 a 23/02           │
│                              │
│  Juntos somamos 68 dias      │
│        Meta batida           │
│                              │
│  Com: Ana, Léo, Rui          │
│  Marquei 14 de 21  (opcional)│
└──────────────────────────────┘
```

## 4. Regras [proposta]

- Só quem participa agora gera o cartão. Quem saiu não gera.
- Disponível a partir de **2 dias depois do último dia** do desafio: ainda dá para marcar "ontem", e o dia ativo de tarefa privada só entra no total no dia seguinte.
- Cada pedido lê o estado atual. Quem retira a autorização, sai ou apaga a conta deixa de aparecer nos cartões gerados depois. **Imagem já baixada não é recolhida**, e a tela diz isso ao pedir a autorização.
- A autorização vale por desafio, vem desligada, não passa para a rodada seguinte e pode ser desfeita a qualquer momento.
- A tela não mostra quem autorizou ou recusou; o nome só aparece no cartão.

## 5. Formatos e compartilhamento [proposta]

- PNG em dois tamanhos: **1080×1920** (stories e status) e **1080×1080** (conversa e feed).
- Botão "Compartilhar" usa o compartilhamento do aparelho com o arquivo e o texto; sem suporte, "Baixar imagem" e "Copiar texto".
- Prévia na própria tela antes de qualquer envio.

## 6. Acessibilidade [proposta]

- A rota de texto devolve a frase equivalente ao cartão, usada como `alt` da prévia, no "Copiar texto" e no compartilhamento. Mesma função monta imagem e texto, para não divergirem.
- Contraste mínimo de 4,5:1; texto em tinta escura sobre areia. Coral e dourado só em enfeite.
- Nada dito só por cor ou emoji. Letra mínima de 40 px na imagem.
- Opções como interruptores com rótulo, alcançáveis por teclado; estado de "gerando" anunciado.

## 7. Dados novos e rotas [proposta]

- `participacoes.aparece_no_cartao BOOLEAN NOT NULL DEFAULT false`. Some junto com a participação; não precisa de apagador novo.
- `GET /api/desafios/{id}/cartao.png?formato=alto|quadrado&pontos=0|1&apelido=0|1`
- `GET /api/desafios/{id}/cartao` (mesmas opções): texto, disponibilidade e minha autorização.
- `POST /api/desafios/{id}/cartao/autorizar` com `{on}`.

`modulos/desafios` calcula o que pode entrar; `modulos/cards` (ou um renderizador novo nele) só desenha. Nenhum dos dois lê tarefa. Flag `RETROSPECTIVA_ATIVA`, desligada por padrão.

## 8. Segurança e privacidade [proposta]

- Sessão obrigatória; desafio alheio e inexistente respondem o mesmo 404.
- Resposta com `Cache-Control: no-store` (já vale em `/api`); nada gravado em disco; sem metadados no PNG.
- Limite de pedidos por conta (proposta: 20 a cada 15 minutos), porque desenhar custa CPU. O desenho roda fora do laço assíncrono.
- O termo passa a explicar o cartão e a autorização do apelido (revisão jurídica).
- Log só com contagem de cartões gerados, sem apelido, id ou opções.

## 9. Erros [proposta]

| Situação | Resposta |
|---|---|
| Antes do prazo | 409 `ainda_nao`; a tela diz a partir de quando |
| Não participa ou desafio apagado | 404 |
| Opção inválida | 422 |
| Falha ao desenhar | 500 genérico; botão "Tentar de novo" |
| Aparelho sem compartilhamento | Baixar e copiar |

## 10. Testes [proposta]

- Privacidade: criar tarefa privada com texto marcador e conferir que os dados do cartão e o texto não trazem texto, horário nem quantidade.
- Tabela da seção 3 linha a linha, sobre os dados montados (antes do desenho).
- Grupo com 3 e com 4; meta batida e não batida; apelido autorizado, desfeito, de quem saiu e de quem apagou a conta.
- Prazo de 2 dias com fusos diferentes; acesso de não participante.
- Desenho: tamanho do PNG e apelidos longos ou 10 nomes cabendo.
- Sem teste de componente; conferir prévia e compartilhamento no celular.

## 11. Tarefas em ordem [proposta]

1. Função pura que monta os dados e o texto do cartão, com os testes de privacidade.
2. Migração e rota de autorização.
3. Renderizador nos dois formatos, reaproveitando a fonte e as cores dos cards.
4. Rotas do cartão, limite de pedidos e flag.
5. Tela: autorização, opções, prévia, compartilhar e baixar.
6. Termo, OpenSpec e guia de publicação.

## 12. Decisões do dono [proposta]

1. **Apelidos dos outros no cartão?** Recomendado: sim, só com autorização de cada pessoa. Alternativa mais simples: nunca.
2. **Meus pontos podem aparecer?** Recomendado: sim, desligado por padrão.
3. **Onde gerar?** Recomendado: no servidor.
4. **Cartão para grupo com menos de 4?** Recomendado: sim, sem número do grupo.
5. **Endereço do site no rodapé?** Recomendado: sim, quando houver domínio definitivo.
