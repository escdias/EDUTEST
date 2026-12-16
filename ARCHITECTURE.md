# Arquitetura inicial

## Camadas
1. **Core**: modelos, resultados e contratos independentes de fornecedor.
2. **Runner**: executa casos de teste e consolida resultados.
3. **Adapters**: implementam comunicação com APIs, Android ou outros alvos.
4. **Labs**: definem configurações e cenários de cada sistema.
5. **Reports**: exportam resultados e evidências.

## Primeiro recorte (MVP)
Começar por testes de API do EDUAI, desde que exista um ambiente de teste e endpoints documentados. Depois adicionar testes Android por adaptador próprio.

## Estados de execução
- `PASS`: condição esperada verificada.
- `FAIL`: condição verificada e não satisfeita.
- `BLOCKED`: não foi possível executar ou obter evidência suficiente.
- `NOT_RUN`: ainda não executado.

## Segurança
Segredos somente em variáveis de ambiente ou gerenciador de segredos. Não registrar tokens, dados pessoais ou conteúdo sensível nos relatórios.
