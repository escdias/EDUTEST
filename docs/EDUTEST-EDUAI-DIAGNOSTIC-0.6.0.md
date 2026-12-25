# EDUTEST 0.6.0 — Diagnóstico local de backup EDUAI

## Objetivo

Evoluir o validador 0.5.0 com inventário, diagnósticos orientados, comparação de snapshots por contagem e uma interface offline para Android. O validador continua **somente leitura**: não importa, corrige, edita ou restaura dados no EDUAI.

## Compatibilidade

- `eduai-local-backup`, schema 2: cobertura dos sete grupos funcionais e check-ins.
- Schema 1: valida os quatro grupos legados e mantém o resultado geral `BLOCKED`, pois não contém os dados necessários para provar a cobertura dos sete grupos.
- Schema acima de 2: `BLOCKED`; não tenta interpretar campos desconhecidos.

## Diagnóstico

O relatório acrescenta `data_inventory`, `diagnostic_summary` e `diagnostics`.

- `INFO`: coleções vazias ou ausência de alertas adicionais.
- `WARNING`: cobertura parcial, schema não suportado, backup inteiramente vazio, arquivo próximo do limite ou data de exportação muito futura.
- `ERROR`: verificações estruturais ou de integridade reprovadas.

Uma coleção vazia isolada não reprova o backup: ela pode estar vazia intencionalmente. O status de validação continua sendo `PASS`, `FAIL` ou `BLOCKED`.

## Execução local via Python

Validar um backup:

```bash
python tools/diagnose_eduai_backup.py /caminho/privado/EDUAI-backup.json \
  --report /caminho/privado/relatorio-edutest.json
```

Por padrão, o relatório não registra o nome do arquivo. Use `--include-source-name` apenas quando isso for útil e seguro.

Comparar duas exportações:

```bash
python tools/compare_eduai_backups.py backup-anterior.json backup-atual.json \
  --report comparacao-edutest.json
```

A comparação mostra somente contagens por coleção. Uma diferença de contagem não prova, por si só, perda ou criação indevida de dados.

Códigos de saída: `0` = PASS; `1` = FAIL; `2` = BLOCKED; `3` = falha ao salvar o relatório.

## Uso no Android sem Python

1. Baixe `eduai-backup-diagnostic.html` para o aparelho.
2. Abra o arquivo pelo gerenciador de arquivos e escolha o navegador (Chrome, por exemplo). Depois que a página abrir, a internet pode ser desligada.
3. Em **Validar backup**, selecione o JSON exportado pelo EDUAI.
4. Leia o status, as contagens e os diagnósticos.
5. Toque em **Baixar relatório JSON** para salvar apenas o relatório sintético.
6. Para comparar snapshots, selecione o backup anterior e o atual na segunda seção.

A página processa os arquivos na memória local do navegador. Não contém chamadas de rede, bibliotecas externas, analytics, cookies, API ou upload. O relatório não reproduz títulos, notas, descrições nem valores financeiros.

## Privacidade obrigatória

- O EDUTEST está em repositório público. Nunca envie backup pessoal para o GitHub, Actions, Issues, Pull Requests ou artefatos.
- Use somente fixtures sintéticas na CI.
- Mantenha os arquivos JSON originais e os relatórios privados no armazenamento do aparelho.
- A validação não é uma restauração nem uma garantia de que o aplicativo inteiro esteja íntegro; ela verifica estrutura e consistência dos dados exportados.
- Nunca edite o JSON original com base em uma recomendação automática. Gere nova exportação e preserve uma cópia íntegra antes de qualquer ação.
