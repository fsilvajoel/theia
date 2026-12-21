# Tasks

> **SUSPENSO: crise fora do MVP; não despachar.** Decisão do Joel (16/12/2026), reafirmada em 21/12/2026.

## 1. Processo de revisão e versionamento

- [ ] 1.1 Definir registro de aprovação (revisor psicólogo, data, versão e decisão) sem inserir termos clínicos novos; verificar com teste de validação que versão sem aprovação não passa no gate
- [ ] 1.2 Definir formato de versão imutável e histórico de mudanças da lista; verificar com teste que alteração cria versão nova e mantém a anterior rastreável

## 2. Corpus e critérios

- [ ] 2.1 Preparar procedimento para corpus sintético positivo/negativo revisado, sem conversas reais; verificar com teste de lint/validação que fixture não contém telefone, segredo ou payload real
- [ ] 2.2 Bloquear aprovação diante de qualquer falso negativo no corpus e registrar falso positivo para aceite profissional; verificar com testes unitários de tabela cobrindo ambas as classes
- [ ] 2.3 Exigir reaprovação para mudança na lista ou normalização; verificar com teste que alteração invalida o aceite da versão anterior

## 3. Protocolo e gate operacional

- [ ] 3.1 Confirmar compatibilidade do detector com protocolo fixo, sem IA e não desligável; verificar com teste de integração que a detecção pausa lembretes, envia CVV 188/SAMU 192 e alerta humano
- [ ] 3.2 Executar checklist de aprovação com psicólogo identificado antes da ativação; verificar com registro sanitizado de aceite e resultado da suíte de detecção MC-10
