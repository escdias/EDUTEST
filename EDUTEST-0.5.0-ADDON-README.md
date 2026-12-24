# EDUTEST 0.5.0 — EDUAI Backup Validator

Módulo aditivo para validar backups locais do EDUAI com segurança e sem alterar dados.

- Implementação: `src/edutest/integrations/eduai_backup.py`
- CLI: `tools/validate_eduai_backup.py`
- Testes: `tests/test_eduai_backup_validator.py`
- Fixture sintética: `tests/fixtures/eduai_backup_valid_v2.json`
- Documentação: `docs/EDUTEST-EDUAI-BACKUP-VALIDATOR.md`

Este pacote é um **overlay aditivo** para a base EDUTEST 0.4.0. Ele não substitui nem remove os módulos existentes. O workflow de integração copia os arquivos adicionados, executa a suíte completa e publica um relatório demonstrativo sem dados pessoais.

Não inclua backups reais do EDUAI no repositório público.
