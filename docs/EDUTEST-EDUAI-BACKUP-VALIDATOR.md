# EDUTEST 0.5.0 — Validador de backup local do EDUAI

## Objetivo

Adicionar ao EDUTEST um validador **somente leitura** para arquivos JSON exportados pelo EDUAI. O módulo confere formato, versão de schema, tipos de dados, IDs, datas, referências entre hábitos e check-ins e limites de progresso das metas.

O validador não importa o backup no aplicativo, não chama a API do EDUAI, não altera o arquivo e não precisa de créditos externos.

## Compatibilidade

- Formato esperado: `eduai-local-backup`.
- Schema 2: valida os sete grupos funcionais e o vínculo auxiliar dos check-ins de hábitos.
- Schema 1: valida parcialmente os quatro grupos legados e marca a cobertura dos grupos novos como `BLOCKED`; não presume que dados ausentes sejam defeito.
- Schema futuro: `BLOCKED` até que a estrutura seja auditada.

Grupos do schema 2: `finances`, `tasks`, `notes`, `areaRecords`, `habits`, `commitments` e `goals`. `habitCheckins` é validado separadamente como coleção associada a `habits`.

## Execução

Na raiz do repositório:

```bash
python tools/validate_eduai_backup.py caminho/backup.json --report reports/eduai-backup-validation.json
```

Códigos de saída: `0` = PASS; `1` = FAIL; `2` = BLOCKED.

## Conteúdo do relatório

O JSON registra versão do validador, metadados do backup, resumo PASS/FAIL/BLOCKED, verificações e evidências por caminho de campo. **Não copia texto de notas, títulos, descrições, valores financeiros nem outros conteúdos pessoais** para o relatório.

## Privacidade e operação segura

- Não envie backups pessoais ao repositório público EDUTEST.
- Não adicione backups pessoais a Issues, Pull Requests ou logs públicos.
- Use fixtures sintéticas para CI e demonstrações.
- Para uma validação privada, execute localmente em ambiente confiável e mantenha o relatório no armazenamento privado.
- O arquivo de origem é aberto apenas para leitura; o código não implementa escrita nele.

## Cobertura automatizada incluída

A suíte inclui casos de schema 2 válido, coleções vazias, grupo ausente, tipo incorreto, ID duplicado, check-in órfão, progresso fora de faixa, check-in duplicado no período, schema antigo, schema futuro, JSON malformado, chave JSON repetida, arquivo inexistente e ausência de conteúdo pessoal no relatório.
