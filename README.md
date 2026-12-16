# EDUTEST

**Plataforma modular de automação e validação de software.**

Versão **0.3.0 — Dashboard Web inicial**. O núcleo permanece independente e agora oferece um painel visual responsivo, API, histórico SQLite e relatórios JSON.

## O que esta versão faz

- Executa cinco autotestes seguros do próprio núcleo EDUTEST.
- Classifica resultados como `PASS`, `FAIL`, `BLOCKED` ou `NOT_RUN`.
- Registra execuções e resultados em SQLite.
- Exibe indicadores e histórico em um dashboard web responsivo.
- Permite consultar detalhes e baixar relatório JSON.
- Protege o dashboard com HTTP Basic quando credenciais são configuradas; em `EDUTEST_ENV=production`, credenciais são obrigatórias.

**Limite importante:** o botão “Executar autoteste” testa somente o próprio EDUTEST. Esta versão ainda não executa testes em EDUAI, aplicativos Android, sites ou APIs externas. Isso será feito por adaptadores específicos, com alvos e permissões definidos.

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

Instalar:
```bash
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
```

## Iniciar o dashboard

```bash
edutest dashboard
```

Acesse `http://127.0.0.1:8765` no mesmo dispositivo/ambiente em que o servidor está rodando.

Para configurar a porta:
```bash
edutest dashboard --host 127.0.0.1 --port 8765
```

Para executar em um serviço de hospedagem, use o comando de inicialização abaixo e configure HTTPS no provedor:
```bash
edutest dashboard --host 0.0.0.0 --port 8000
```

Antes de publicar em ambiente acessível pela internet, configure estas variáveis no painel seguro do provedor:
- `EDUTEST_ENV=production`
- `EDUTEST_USERNAME` com um nome de usuário próprio
- `EDUTEST_PASSWORD` com uma senha forte e exclusiva
- `EDUTEST_DB_PATH` apontando para armazenamento persistente

Não inclua senhas em arquivos versionados ou no ZIP. Use os campos de variáveis/segredos do provedor. SQLite precisa de disco persistente no serviço de hospedagem para preservar o histórico entre reinicializações.

## API disponível

- `GET /api/health` — saúde e versão do serviço.
- `GET /api/overview` — indicadores acumulados e estado dos ambientes.
- `POST /api/runs/self-test` — executa cinco verificações internas e grava o histórico.
- `GET /api/runs` — lista execuções recentes.
- `GET /api/runs/{run_id}` — detalhes e resultados da execução.
- `GET /api/runs/{run_id}/report.json` — relatório JSON para download.
- `GET /docs` — documentação interativa da API (proteger junto com o dashboard).

## Testes automatizados

```bash
python -m pytest
```

## Segurança

- Em produção, o aplicativo recusa acesso sem `EDUTEST_USERNAME` e `EDUTEST_PASSWORD`.
- Use HTTPS no provedor de hospedagem; HTTP Basic não deve trafegar por HTTP público sem TLS.
- Não armazene tokens, senhas, chaves ou dados sensíveis nos relatórios.
- Não conecte ambientes de produção sem autorização e critérios de teste explícitos.

## Próxima etapa

Implementar adaptadores para aplicações e APIs externas, começando por um ambiente de homologação do EDUAI. A integração só será considerada ativa após testes de conectividade, autenticação, critérios de aceitação e evidências.
