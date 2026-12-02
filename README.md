# Prova de equivalência: sistema de cartões em COBOL migrado para Python

> **15.300 transações. Mesma entrada, mesmo resultado, campo a campo. Zero diferença.**

Este repositório mostra, com código que qualquer pessoa pode rodar, como modernizar um sistema antigo **sem mudar o que ele faz** e, de quebra, deixar os dados prontos para uso com inteligência artificial.

Autoria: **TARIQ Tech** · coautoria: **Tatiana Florentino**

---

## Sumário

1. [O problema, em linguagem simples](#1-o-problema-em-linguagem-simples)
2. [O que fizemos](#2-o-que-fizemos)
3. [Como funciona a prova de equivalência](#3-como-funciona-a-prova-de-equivalência)
4. [Resultados](#4-resultados)
5. [O que a comparação encontrou: regras escondidas](#5-o-que-a-comparação-encontrou-regras-escondidas)
6. [Dados prontos para IA](#6-dados-prontos-para-ia)
7. [Como rodar no seu computador](#7-como-rodar-no-seu-computador)
8. [O que tem em cada pasta](#8-o-que-tem-em-cada-pasta)
9. [Perguntas frequentes](#9-perguntas-frequentes)
10. [Glossário](#10-glossário)
11. [Procuramos o próximo case](#11-procuramos-o-próximo-case)

---

## 1. O problema, em linguagem simples

Muitas empresas, bancos e órgãos públicos ainda rodam sistemas escritos há 20, 30 ou 40 anos. O mais conhecido é o **COBOL**, uma linguagem criada em 1959 que até hoje processa pagamentos, cartões, folhas de pagamento e benefícios.

Esses sistemas funcionam, mas criam três dificuldades:

- **Pouca gente sabe mexer neles.** Os especialistas estão se aposentando.
- **Os dados ficam presos.** Ferramentas modernas, inclusive de inteligência artificial, não conseguem ler os arquivos com facilidade.
- **Ninguém tem coragem de trocar.** Se a versão nova calcular um centavo diferente, o prejuízo é real.

O terceiro ponto é o mais importante. A pergunta que todo gestor faz é: **"como eu sei que o sistema novo faz exatamente o que o antigo fazia?"** Este repositório responde essa pergunta com testes, não com promessas.

## 2. O que fizemos

Usamos como exemplo uma **aplicação de cartões de crédito de código aberto**, escrita em COBOL, com 31 programas e cerca de 20.650 linhas (veja o [NOTICE](NOTICE)). Escolhemos o programa mais sensível: o **lançamento diário de transações**. Ele lê as compras do dia e, para cada uma:

1. confere se o cartão existe;
2. confere se a conta existe;
3. confere se a compra cabe no limite;
4. confere se a conta não está vencida;
5. se passou em tudo, **lança** a compra e atualiza os saldos; se não passou, **recusa** e registra o motivo.

O trabalho seguiu os 7 passos do método TARIQ:

| Passo | O que foi feito neste case |
|---|---|
| 1. Entender | Leitura dos 31 programas e escolha do módulo piloto |
| 2. Raio-X | Inventário automático: programas, arquivos, ligações entre eles (`resultados/inventario_programas.json`) |
| 3. Risco e custo | O piloto mexe em dinheiro, mas é pequeno (731 linhas) e roda sem tela |
| 4. Plano em etapas | Primeiro rodar o original, depois reescrever, depois comparar, só então expor os dados |
| 5. Convivência antigo + novo | Os dois sistemas leem a mesma entrada e gravam no mesmo formato |
| 6. Documentação com IA | Cada regra de negócio virou um item numerado (R1 a R9) no código e no dicionário de dados |
| 7. Entrega e sustentação | Código novo, comparador, cenários de teste e camada de dados, tudo neste repositório |

## 3. Como funciona a prova de equivalência

Pense numa conferência de caixa: duas pessoas contam o mesmo dinheiro separadamente e comparam os totais. Se baterem, ninguém precisa confiar em ninguém.

Aqui é igual:

```
            mesmo lote de transações
              /                  \
   sistema antigo (COBOL)     sistema novo (Python)
              \                  /
          comparador campo a campo
                     |
        relatório: igual ou diferente, e onde
```

O comparador confere **tudo** o que o programa grava: saldo de cada conta, saldo por categoria, cada transação lançada, cada recusa com o seu motivo e o código de retorno do lote. O único campo ignorado é a hora do processamento, que muda a cada execução.

**Por que 50 lotes inventados?** Os dados de exemplo só geravam um tipo de recusa. Então criamos lotes que forçam todos os caminhos: cartão que não existe, conta apagada, conta vencida, limite baixo, pagamentos e estornos, valores enormes. Se existir uma diferença escondida, é aí que ela aparece.

**Como saber se a prova funciona?** Colocamos dois erros de propósito na versão nova, um de cada vez. O comparador acusou os dois, em 44 e em 49 dos 50 lotes. Um teste que não pega erro plantado não prova nada.

## 4. Resultados

| Verificação | Resultado |
|---|---|
| Lotes comparados | 51 (1 original + 50 gerados para forçar todos os caminhos) |
| Transações | 15.300 |
| Diferenças | **0** |
| Erros plantados detectados | 2 de 2 (em 44 e em 49 dos 50 lotes) |
| Tempo para rodar tudo | cerca de 7 segundos |

Desfecho das 15.000 transações dos lotes adversariais, idêntico nos dois sistemas:

| Desfecho | Quantidade |
|---|---:|
| Lançadas | 7.581 |
| Recusadas por limite | 4.583 |
| Recusadas por conta vencida | 1.408 |
| Recusadas por cartão inexistente | 873 |
| Recusadas por conta inexistente | 555 |

O relatório completo está em `resultados/equivalencia_cenarios.json`.

## 5. O que a comparação encontrou: regras escondidas

Sistemas antigos guardam regras que ninguém lembra que existem. A versão nova **preserva todas** (é isso que a equivalência garante) e o repositório **documenta cada uma**, para o negócio decidir depois o que corrigir.

| # | Regra escondida | Exemplo testado | Por que importa |
|---|---|---|---|
| 1 | Pagar a fatura **reduz** o limite disponível | Limite 1.000, compras 900, pagamentos 400: uma compra de 200 é recusada, embora o uso real seja 700 | Cliente em dia tem compra negada |
| 2 | Pagamento recusado por "estouro de limite" | Nos lotes de teste, 497 de 1.218 pagamentos recusados foram por limite | Quem mais precisa pagar não consegue |
| 3 | Truncamento silencioso | Limite 5.000, uso de 1 bilhão: uma compra de 500 é aceita | Brecha em valores extremos |
| 4 | Um motivo de recusa apaga o outro | Conta vencida e acima do limite aparece só como "vencida" | Relatórios contam menos estouros do que existem |
| 5 | Estado oculto | Um registro novo herda 22 caracteres do registro lido antes | Quebra integrações que comparam registros |

A comparação também pegou erros que uma revisão de código deixaria passar:

- campos da conta lidos 8 posições fora do lugar na primeira versão nova;
- os 22 caracteres do estado oculto (regra 5);
- o compilador configurado com a convenção de sinal errada.

**Por que não corrigir já?** Porque corrigir durante a migração mistura dois riscos e apaga a prova. O caminho seguro é migrar igual, provar que está igual e só então corrigir, uma regra por vez, com o comparador medindo cada mudança.

## 6. Dados prontos para IA

Depois da prova, os dados saem do formato antigo (registros de tamanho fixo, números com sinal escondido no último dígito) e viram um banco de dados comum, que um assistente de IA consegue consultar sem tocar no sistema antigo.

| Arquivo | O que é |
|---|---|
| `ia/schema.sql` | 7 tabelas PostgreSQL. Cada coluna indica o campo de origem |
| `ia/dicionario.json` | O significado de cada campo e as regras R1 a R9, em português |
| `ia/carregar.py` | Carrega os resultados do lançamento no banco |
| `ia/api.py` | API só de leitura: conta, transações, recusas, resumo do lote e dicionário |
| `ia/ferramentas_ia.json` | 6 ferramentas no formato que os modelos de IA com chamada de ferramentas usam |

Exemplo de pergunta e resposta:

> **Pergunta:** "Por que a transação S001000000000013 foi recusada?"
> **Resposta da ferramenta:** recusada · motivo 103 · "a transação tem data posterior à data de expiração da conta" · regra R4

**Cuidados com dados pessoais:** a camada é só de leitura e deixa de fora documento, data de nascimento e telefone do cliente.

## 7. Como rodar no seu computador

### 7.1 O que instalar

| Programa | Para quê | Como instalar |
|---|---|---|
| Git | Baixar os repositórios | já vem no Mac e na maioria dos Linux |
| GnuCOBOL 3.x | Rodar o COBOL original | Mac: `brew install gnucobol` · Ubuntu/Debian: `sudo apt install gnucobol` |
| Python 3.11 ou mais novo | Rodar a versão nova e o comparador | Mac: `brew install python` · Ubuntu/Debian: `sudo apt install python3` |

Confira se deu certo:

```bash
cobc --version      # deve mostrar 3.x
python3 --version   # deve mostrar 3.11 ou mais
```

### 7.2 Baixar este repositório e o sistema original

O código COBOL original **não** está copiado aqui. Ele é baixado do projeto de origem, que tem a própria licença:

```bash
git clone https://github.com/tariqtech-br/tariq-prova-equivalencia-cobol
cd tariq-prova-equivalencia-cobol
git clone https://github.com/aws-samples/aws-mainframe-modernization-carddemo origem
```

### 7.3 Compilar o programa COBOL original

```bash
cd legado
cobc -x LOADIDX.cbl
cobc -x DUMPIDX.cbl
cobc -x -fsign=EBCDIC -I ../origem/app/cpy -o CBTRN02C ../origem/app/cbl/CBTRN02C.cbl
cd ..
```

O `-fsign=EBCDIC` é obrigatório: ele diz ao compilador como os dados de exemplo guardam o sinal dos números. Sem ele, o comparador acusa diferença (foi um dos erros que a prova pegou).

### 7.4 Rodar a prova

```bash
cd moderno
python3 scenarios.py 50
```

O que acontece: o script gera 50 lotes, roda cada um no COBOL e no Python e compara. Cada linha mostra `OK` ou `DIVERGE`. O resumo fica em `execucoes/equivalencia_cenarios.json`.

### 7.5 Subir a API para IA (opcional)

```bash
cd ../ia
python3 carregar.py ../execucoes/cenarios/001/in ../execucoes/cenarios/001/modern carddemo.db
python3 api.py carddemo.db 8077
```

Teste no navegador: `http://127.0.0.1:8077/resumo`

## 8. O que tem em cada pasta

| Pasta | Conteúdo |
|---|---|
| `legado/` | Programas auxiliares em COBOL que carregam e descarregam os arquivos indexados, e o script que roda o programa original |
| `moderno/` | A versão nova (`posting.py`, com as regras R1 a R9 comentadas), o leitor do formato antigo, o comparador e o gerador de cenários |
| `ia/` | Banco de dados, dicionário, carga, API e ferramentas para IA |
| `resultados/` | Inventário dos 31 programas e relatórios de equivalência |

## 9. Perguntas frequentes

**Isso substitui o mainframe?**
Não necessariamente. A prova permite rodar o antigo e o novo lado a lado pelo tempo que for preciso, e desligar o antigo só quando a comparação ficar limpa por um período combinado.

**E se o sistema for grande?**
O método é o mesmo, módulo por módulo. O comparador e os cenários adversariais continuam valendo para cada parte migrada.

**Funciona para outras linguagens?**
Sim. A prova compara entradas e saídas, então não depende da linguagem: macros de planilha, sistemas desktop, Java ou PHP antigos, regras escritas dentro do banco de dados.

**Os números deste case vêm de um cliente?**
Não. Vêm de um sistema de demonstração de código aberto, rodado de verdade. Todos os números podem ser reproduzidos com os passos da seção 7.

## 10. Glossário

| Termo | Significado |
|---|---|
| COBOL | Linguagem de programação de 1959, muito usada em bancos e governo |
| Mainframe | Computador de grande porte onde esses sistemas costumam rodar |
| Equivalência | O sistema novo produz exatamente o mesmo resultado que o antigo |
| Lote | Conjunto de transações processadas de uma vez, normalmente à noite |
| Cenário adversarial | Lote montado de propósito para forçar casos raros e difíceis |
| Teste de mutação | Colocar um erro proposital para confirmar que o teste percebe |
| Arquivo indexado | Arquivo antigo onde cada registro é encontrado por uma chave, como um fichário |
| Sinal embutido | Forma antiga de guardar números negativos trocando o último dígito por uma letra |

## 11. Procuramos o próximo case

Queremos repetir isso com um sistema de verdade. Se a sua empresa depende de:

- macros de planilha que viraram o sistema da empresa;
- sistema desktop dos anos 2000 que ninguém quer mexer;
- Java ou PHP em versões antigas, com medo de atualizar;
- regras de negócio escritas dentro do banco de dados,

fale com a TARIQ: **contato@tariqtech.com.br** · [tariqtech.com.br](https://tariqtech.com.br)

Oferecemos um Raio-X do sistema sem custo e condições de case para migrar o primeiro módulo, com prova de que nada mudou.

---

TARIQ Tech · *Evolua sem parar a operação.*
