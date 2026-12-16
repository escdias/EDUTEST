# EDUTEST

Plataforma modular de automação e validação de software.

## Objetivo
Executar testes reproduzíveis, comparar resultados esperados e obtidos, registrar evidências e gerar relatórios. O núcleo é independente; adaptadores conectam ambientes específicos. O primeiro laboratório será o EDUAI.

## Estado
Fundação inicial — ainda não conectada ao EDUAI.

## Requisitos
- Python 3.11+
- pip

## Instalação
```bash
python -m venv .venv
# Linux/macOS:
source .venv/bin/activate
# Windows:
.venv\Scripts\activate
pip install -e ".[dev]"
```

## Executar testes
```bash
pytest
```

## Princípios de confiabilidade
- Um teste só passa quando a condição verificável é satisfeita.
- Falhas e testes bloqueados são estados distintos.
- Não armazenar tokens, senhas ou segredos no repositório.
- Testes que alteram dados devem usar ambientes de homologação ou dados descartáveis.

## Estrutura
- `src/edutest/core`: modelos e contratos centrais.
- `src/edutest/adapters`: integrações com sistemas externos.
- `labs/eduai`: configuração e casos específicos do laboratório EDUAI.
- `tests`: testes do próprio EDUTEST.
- `reports`: relatórios gerados (não versionar dados sensíveis).
