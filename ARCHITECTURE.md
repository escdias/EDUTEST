# Arquitetura EDUTEST 0.4.0

1. **Core:** modelos, classificação e consolidação.
2. **Storage:** histórico SQLite das execuções internas do dashboard.
3. **Reports:** relatórios JSON.
4. **Dashboard/API:** painel web responsivo e API interna.
5. **External HTTP adapter:** suíte declarativa GET/HEAD, validação de status e campos JSON, chamada pela CLI.
6. **Próximos adaptadores:** autenticação segura para homologação, APIs autenticadas, interface web e Android — ainda não implementados.

O adaptador externo não executa código remoto, não envia credenciais, não segue redirecionamentos e limita cada suíte a 25 verificações.
