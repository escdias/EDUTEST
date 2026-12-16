# Arquitetura EDUTEST 0.3.0

## Camadas

1. **Core:** modelos, classificação, execução e consolidação dos testes.
2. **Storage:** histórico de execuções e resultados em SQLite.
3. **Reports:** construção e exportação de relatórios JSON.
4. **Dashboard/API:** interface web responsiva e endpoints REST.
5. **Adapters (futuro):** integrações isoladas com APIs, Android e outros sistemas.
6. **Labs (futuro):** cenários e dados específicos de cada sistema.

## Fluxo do autoteste

`Dashboard → API → TestRunner/Core → TestResult → SQLite → Dashboard/Relatório`

## Estados

- `PASS`: condição satisfeita.
- `FAIL`: execução concluída e condição não satisfeita.
- `BLOCKED`: exceção ou impedimento impossibilitou a avaliação.
- `NOT_RUN`: caso registrado, mas ainda não executado.

## Persistência

SQLite guarda cada execução e seus resultados em tabelas separadas. O caminho do banco é configurável com `EDUTEST_DB_PATH`; o padrão é `data/edutest.sqlite3`.

Em hospedagem, usar armazenamento persistente. O sistema não deve presumir que o disco temporário de um contêiner preserve histórico após reinicializações.

## Segurança

Acesso pode ser protegido por HTTP Basic com `EDUTEST_USERNAME` e `EDUTEST_PASSWORD`. Em `EDUTEST_ENV=production`, a ausência das duas variáveis bloqueia o acesso. É obrigatório usar HTTPS em publicação pública. Segredos nunca devem ser incluídos no repositório.

## Limites da versão

O dashboard e a API executam apenas autotestes internos do EDUTEST. O EDUAI aparece como ambiente planejado, não conectado. Testes externos exigem adaptadores dedicados, homologação, escopos autorizados, dados de teste e critérios de aceitação.
