# Prova de equivalência: lançamento de cartões COBOL → Python

Migração de um módulo financeiro em COBOL com **prova automática de que nada mudou**,
seguida de uma **camada de dados pronta para IA**.

## Resultado
- 51 lotes (1 original + 50 adversariais), 15.300 transações, **0 divergências**, campo a campo.
- Teste de mutação: 2 erros plantados na versão nova foram detectados em 44/50 e 49/50 lotes.
- 5 regras escondidas documentadas (ex.: pagamento reduz o limite disponível).

## Como rodar
Requisitos: GnuCOBOL 3.x (com arquivos indexados), Python 3.11+.
```bash
git clone https://github.com/aws-samples/aws-mainframe-modernization-carddemo origem
cd legado && cobc -x LOADIDX.cbl && cobc -x DUMPIDX.cbl
cobc -x -I ../origem/app/cpy -o CBTRN02C ../origem/app/cbl/CBTRN02C.cbl && cd ..
cd moderno && python3 scenarios.py 50      # roda legado e moderno e compara
```
Ajuste os caminhos no topo de `run_cobol.sh` e `scenarios.py`.

## Estrutura
| Pasta | Conteúdo |
|---|---|
| `legado/` | Carga e descarga de arquivos indexados, execução do programa original |
| `moderno/` | Versão nova (regras R1–R9 comentadas), comparador e gerador de cenários |
| `ia/` | Esquema PostgreSQL, dicionário de dados, carga, API somente leitura, ferramentas para IA |
| `resultados/` | Inventário dos 31 programas e relatórios de equivalência |

## Método (7 passos TARIQ)
Entender · Raio-X · Risco e custo · Plano em etapas · Convivência antigo + novo · Documentação com IA · Entrega e sustentação.
