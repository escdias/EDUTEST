# EDUTEST

**Plataforma modular de automação e validação de software.**

Versão **0.4.0 — primeiro adaptador HTTP para APIs externas**. Mantém o dashboard, histórico SQLite, relatórios JSON e autotestes internos da versão 0.3.0; acrescenta execução de suítes declarativas contra endpoints HTTP/HTTPS.

## O que há de novo

- Testes externos de endpoints com métodos **GET e HEAD**.
- Validação do status HTTP esperado.
- Validação opcional de um campo JSON por caminho com pontos, por exemplo `service.state`.
- Classificação padronizada `PASS`, `FAIL` e `BLOCKED`.
- Relatório JSON de cada suíte executada.
- Limite de 25 verificações por suíte e timeout de 8 segundos por chamada.

## Limites e segurança desta versão

- Não executa comandos, scripts ou código fornecido pela aplicação testada.
- Não realiza POST/PUT/DELETE, não segue redirecionamentos e não aceita credenciais embutidas na URL.
- Não há suporte a login/token, cookies, testes de interface visual ou aplicativos Android nesta versão.
- Use somente endpoints que você controla ou tem autorização expressa para testar. Comece por homologação, nunca por produção.
- A configuração de exemplo contém `SEU-DOMINIO.com`: substitua pelo endereço de um ambiente autorizado antes de executar.
- Não coloque senhas, tokens ou dados pessoais no arquivo de configuração.

## Requisitos e instalação

Python 3.11 ou superior.

```bash
python -m venv .venv
```

Linux/macOS: `source .venv/bin/activate`  
Windows: `.venv\Scripts\activate`

```bash
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
```

## Executar testes externos

1. Copie `api-suite.example.json` para `minha-suite.json`.
2. Substitua `SEU-DOMINIO.com` por um endpoint de homologação autorizado.
3. Ajuste `expected_status` e, se necessário, `json_path` e `expected_value`.
4. Execute:

```bash
edutest test-api --config minha-suite.json --output reports/relatorio-api.json
```

Código de saída: `0` quando todos os testes passam; `1` quando há `FAIL` ou `BLOCKED`; `2` quando a configuração não pode ser carregada ou validada.

Exemplo de configuração:

```json
{
  "suite_name": "API de homologação",
  "tests": [
    {
      "test_id": "API-001",
      "name": "Saúde do serviço",
      "method": "GET",
      "url": "https://homologacao.seudominio.com/api/health",
      "expected_status": 200,
      "json_path": "status",
      "expected_value": "ok"
    }
  ]
}
```

## Dashboard

```bash
edutest dashboard
```

Acesse `http://127.0.0.1:8765` no mesmo ambiente. Para publicação, configure `EDUTEST_ENV=production`, `EDUTEST_USERNAME` e `EDUTEST_PASSWORD` no gerenciador seguro do provedor e use HTTPS. Não versione segredos.

## API interna

- `GET /api/health`
- `GET /api/overview`
- `POST /api/runs/self-test`
- `GET /api/runs`
- `GET /api/runs/{run_id}`
- `GET /api/runs/{run_id}/report.json`

O adaptador HTTP externo é executado pela CLI nesta versão; ainda não está exposto como endpoint no dashboard.

## Testes automatizados do projeto

```bash
python -m pytest -q
```
