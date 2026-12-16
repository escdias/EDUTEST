# Arquitetura do EDUTEST

## Objetivo

Manter o motor de testes independente dos sistemas testados. Integrações específicas devem ser implementadas em adaptadores, sem acoplar o núcleo a fornecedores ou plataformas.

## Camadas

1. **Core:** modelos, estados, execução e consolidação.
2. **CLI:** interface para iniciar execuções e solicitar relatórios.
3. **Reports:** serialização dos resultados.
4. **Adapters (futuro):** comunicação com APIs, aplicativos Android e outros alvos.
5. **Labs (futuro):** cenários, dados e critérios de cada sistema, começando pelo EDUAI.

## Estados

- `PASS`: condição satisfeita.
- `FAIL`: condição não satisfeita após execução.
- `BLOCKED`: execução impedida ou inconclusiva.
- `NOT_RUN`: ainda não executado.

## Fluxo

`Caso de teste → Runner → TestResult → Summary → Relatório`

## Limites atuais

A versão 0.2.0 é uma fundação técnica local. A CLI executa um cenário demonstrativo; não acessa o EDUAI, não controla dispositivos Android e não executa testes externos sem adaptadores.

## Segurança

Segredos devem ser fornecidos por variáveis de ambiente ou gerenciador de segredos. Evitar registrar credenciais, dados pessoais ou conteúdo sensível nas evidências e relatórios.
