# EDUTEST 0.6.0 — Diagnóstico local EDUAI

Addon aditivo para o repositório EDUTEST 0.5.0. Atualiza o validador Python, inclui comparação de snapshots por contagem e uma página HTML offline para Android.

## O que muda

- Relatório com inventário dos sete grupos e contagem de check-ins.
- Diagnósticos `INFO`, `WARNING` e `ERROR`, com orientação de próximo passo.
- Compatibilidade explícita: schema 2 validado integralmente; schema 1 permanece `BLOCKED` para cobertura total; schema futuro é bloqueado sem presumir compatibilidade.
- Comparação de dois backups baseada apenas em contagens por coleção e metadados.
- CLI local com opção de ocultar o nome do arquivo e proteção contra sobrescrever a origem.
- Ferramenta HTML autossuficiente para validar e comparar backups diretamente no navegador Android, sem rede.

## Privacidade

O backup real usado para a verificação privada não faz parte deste pacote. CI usa somente a fixture sintética já presente no EDUTEST. A página HTML não tem `fetch`, `XMLHttpRequest`, WebSocket, bibliotecas externas ou chamadas de rede. Ela lê o arquivo selecionado pela API local do navegador e gera um relatório que o usuário baixa no próprio aparelho.

## Arquivos

- `src/edutest/integrations/eduai_backup.py`
- `tests/test_eduai_backup_diagnostics.py`
- `tests/test_mobile_validator.js`
- `tools/diagnose_eduai_backup.py`
- `tools/compare_eduai_backups.py`
- `tools/eduai-backup-diagnostic.html`
- `docs/EDUTEST-EDUAI-DIAGNOSTIC-0.6.0.md`

## Status

Pacote preparado e validado localmente. A homologação no repositório depende da execução do workflow no GitHub Actions.
