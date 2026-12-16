# EDUTEST

**Plataforma modular de automação e validação de software.**

O EDUTEST foi concebido para executar verificações reproduzíveis, comparar resultados esperados e obtidos, classificar ocorrências e gerar relatórios. O núcleo não depende de um sistema externo; integrações com EDUAI, APIs ou Android serão adicionadas por adaptadores específicos.

## Estado desta versão

Versão **0.2.0 — fundação técnica**.

- Núcleo de execução implementado.
- Estados `PASS`, `FAIL`, `BLOCKED` e `NOT_RUN`.
- Resumo de execução.
- Exportação de relatório JSON.
- Interface de linha de comando.
- Testes automatizados e GitHub Actions.
- Ainda não conectado ao EDUAI. A demonstração não testa funcionalidades reais do EDUAI.

## Requisitos

- Python 3.11 ou superior.
- pip.

## Instalação

```bash
python -m venv .venv
```

Linux/macOS:
```bash
source .venv/bin/activate
```

Windows:
```powershell
.venv\Scripts\activate
```

Instale o EDUTEST:
```bash
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
```

## Executar

Ajuda:
```bash
edutest --help
```

Cenário demonstrativo:
```bash
edutest run
```

Saída JSON no terminal:
```bash
edutest run --format json
```

Salvar relatório JSON:
```bash
edutest run --output reports/relatorio.json
```

Executar a suíte interna:
```bash
python -m pytest
```

## Significado dos estados

- **PASS:** a condição verificada correspondeu ao esperado.
- **FAIL:** a verificação foi executada, mas o resultado divergiu do esperado.
- **BLOCKED:** uma exceção ou impedimento não permitiu concluir a verificação.
- **NOT_RUN:** caso registrado, mas ainda não executado.

Uma exceção não é tratada como falha funcional: sem uma execução concluída, o resultado é `BLOCKED`.

## Estrutura

```text
.github/workflows/tests.yml   Automação do GitHub Actions
src/edutest/core/models.py    Modelos e estados
src/edutest/core/runner.py    Motor de execução
src/edutest/reports.py        Relatórios JSON
src/edutest/cli.py            Interface de comandos
tests/                        Testes do próprio EDUTEST
```

## Segurança e confiabilidade

- Não coloque tokens, senhas ou chaves no código ou no repositório.
- Use variáveis de ambiente ou um gerenciador de segredos para integrações.
- Testes que alteram dados devem usar homologação ou dados descartáveis.
- Relatórios podem conter dados sensíveis: revise antes de compartilhar.
- Um resultado demonstrativo não comprova a integração com o EDUAI.

## Próxima etapa

Criar um adaptador do laboratório EDUAI, com ambiente de homologação, endpoints documentados, dados de teste e critérios de aceitação verificáveis.
