# Diferencial GlobalSIM — Planejador Multidestinos com Recomendação Automática de Pacotes eSIM

**Status:** Escolhido pela equipe e aprovado pela professora.

**Etapa atual:** Recomendador e Blueprint integrados ao Flask; conectividade com Grafo e Dijkstra implementada e validada em ambiente temporário. A integração definitiva à `dev` permanece pendente.

## 1. Visão geral

O Planejador Multidestinos auxilia o viajante na seleção de um único pacote eSIM compatível com os destinos, a duração da viagem e o consumo estimado. O diferencial integra progressivamente a Tabela Hash, a Árvore B e o Grafo do GlobalSIM.

## 2. Problema a ser resolvido

Uma consulta individual de cobertura não basta para selecionar um pacote que atenda a vários países, à franquia necessária e à duração da viagem. O planejador automatiza essa análise por critérios objetivos e informa a conectividade da rede simulada entre os países do roteiro.

## 3. Funcionalidades

### Etapa 2

- Informar origem, múltiplos destinos, duração e consumo estimado.
- Consultar cobertura por destino e selecionar um pacote compatível com todo o roteiro.
- Comparar franquias e validades, justificar a escolha e informar a ausência de opções.
- Consultar opcionalmente o cliente pelo ID e apresentar seu eSIM e pacote atual.

### Etapa 3

- Calcular caminhos de menor latência entre países consecutivos usando Dijkstra.
- Exibir países intermediários, latências individuais e latência acumulada.
- Informar países ausentes, trechos desconectados e indisponibilidade do Grafo.
- Preservar a ordem do roteiro e a independência da recomendação de pacotes.

## 4. Entradas e saídas

### 4.1. Entradas

`TripPlannerService(country_service, package_service, client_service=None, graph=None)` recebe os serviços compartilhados. O método público é `recommend(origin, destinations, duration_days, data_gb, client_id=None)`.

| Campo | Contrato | Exemplo |
|---|---|---|
| Origem | Código ASCII de duas letras | `BR` |
| Destinos | Lista ou tupla ordenada não vazia | `["PT", "FR", "IT"]` |
| Duração | Inteiro positivo | `25` |
| Consumo | int, float ou Decimal positivo e finito, em GB | `Decimal("8.5")` |
| Cliente | ID inteiro positivo ou None | `58372` |

Os códigos são normalizados para maiúsculas, sem espaços externos. Destinos repetidos mantêm apenas a primeira ocorrência. A cobertura exigida para o pacote aplica-se aos destinos, não à origem nem aos países intermediários encontrados pelo Grafo. O formulário separa destinos por vírgulas e aceita consumo decimal com ponto ou vírgula. Valores booleanos são inválidos nos campos numéricos.

### 4.2. Saídas

Entradas inválidas geram `ValueError` antes das consultas.

| Campos | Conteúdo |
|---|---|
| `origem`, `duracao_dias`, `consumo_gb` | Origem normalizada, duração e consumo em Decimal |
| `destinos`, `destinos_sem_cobertura` | Destinos ordenados com código, país e cobertura; códigos ausentes |
| `status` | `recomendado`, `sem_cobertura` ou `sem_pacote` |
| `pacote_recomendado`, `justificativa` | Pacote ou None e explicação |
| `cliente_id`, `status_cliente` | ID e estado: `nao_informado`, `encontrado`, `nao_encontrado` ou `consulta_indisponivel` |
| `cliente`, `pacote_atual` | Dados encontrados ou None |
| `conectividade` | Status geral, trechos e latência total em ms ou None |

Cada trecho contém `origem`, `destino`, `status`, `caminho` e `latencia_total`. Os estados do trecho são `conectado`, `sem_conexao` e `pais_ausente`. O status geral é `conectado`, `incompleto` ou `indisponivel`. Sem Grafo, a lista de trechos é vazia; com qualquer trecho incompleto, a latência total é None. Os estados da recomendação, consulta ao cliente e conectividade são independentes.

## 5. Algoritmo de recomendação

### 5.1. Cobertura

`CountryService.find(codigo)` consulta a Tabela Hash para cada destino distinto. Se algum destino não possui cobertura cadastrada, a seleção retorna `sem_cobertura`.

### 5.2. Elegibilidade

`PackageService.list_all()` fornece o catálogo. Um pacote deve cobrir todos os destinos e possuir franquia e validade iguais ou superiores ao consumo e à duração solicitados.

### 5.3. Desempate

`min()` seleciona a menor chave `(dados_gb, validade_dias - duracao_dias, codigo)` entre os elegíveis. Não se trata de uma comparação de preços. A ordem do catálogo não altera o resultado. Se não houver opção, retorna `sem_pacote`.

### 5.4. Catálogo

`globalsim/data/packages.json` contém código, nome, franquia, validade e países. Os pacotes Europa cobrem PT, ES, FR e IT; os América cobrem BR, US e CA; o Global cobre os oito países cadastrados.

## 6. Exemplo de funcionamento

Na versão integrada com Grafo e Dijkstra, execute a partir da raiz:

```python
from globalsim.app import create_app

app = create_app()
planner = app.extensions["trip_planner"]
result = planner.recommend("BR", ["PT", "FR", "IT"], 25, 8)
print(result["pacote_recomendado"]["nome"])
print(result["conectividade"])
```

| Pacote | Franquia | Validade | Elegível |
|---|---:|---:|---|
| Europa Basic | 5 GB | 15 dias | Não |
| Europa Plus | 10 GB | 30 dias | Sim |
| Global | 20 GB | 30 dias | Sim |

**Recomendação:** Europa Plus (102), por possuir a menor franquia suficiente entre os elegíveis. Portugal, França e Itália têm cobertura cadastrada.

| Trecho | Caminho | Latência simulada |
|---|---|---:|
| BR → PT | BR → PT | 120 ms |
| PT → FR | PT → FR | 40 ms |
| FR → IT | FR → IT | 25 ms |
| Total | BR → PT → FR → IT | 185 ms |

## 7. Integração com as estruturas de dados

### 7.1. Tabela Hash

`CountryService.find()` consulta a estrutura carregada em memória. Cada destino normalizado gera uma busca, inclusive quando não está cadastrado. A Hash é usada para cobertura, não para calcular caminhos.

### 7.2. Árvore B

`ClientService.find()` usa o ID do cliente como chave na Árvore B. Após a correção da Etapa 2, o valor armazenado na árvore corresponde à posição do registro no array de clientes. O serviço recupera o registro por acesso direto à posição, sem busca sequencial. O pacote atual é consultado por `PackageService.find()` quando há associação. A consulta é opcional e não modifica os registros; o comportamento de busca é o mesmo para clientes ativos e inativos.

### 7.3. Grafo e Dijkstra

O Grafo ponderado e não direcionado representa a rede simulada. Países são vértices e conexões são arestas com pesos positivos em milissegundos. O Flask carrega `network.json` na inicialização e, na versão integrada, injeta `app.extensions["graph"]` no `TripPlannerService`.

`_calculate_connectivity()` cria a sequência `[origin, *destinations]`. A operação `zip(itinerary, itinerary[1:])` forma os pares consecutivos. Para cada trecho, `has_vertex()` verifica os extremos; se existirem, `dijkstra()` retorna caminho e latência ou None quando não há conexão. Um trecho com origem igual ao destino possui latência zero. O total é publicado somente quando todos os trechos estão conectados.

A conectividade não interfere nos critérios de elegibilidade dos pacotes. Dijkstra não reorganiza a ordem da viagem nem calcula trajetos físicos. Os caminhos podem incluir países intermediários que não são destinos comerciais do pacote.

### 7.4. Flask e Blueprint

`globalsim/app.py` inicializa os serviços compartilhados e registra o Blueprint. `globalsim/routes/trip_planner.py` atende GET e POST em `/trip-planner`; GET exibe o formulário, POST converte e valida entradas e chama o serviço. Entradas inválidas recebem HTTP 400; consultas válidas recebem HTTP 200, mesmo sem recomendação. `globalsim/templates/trip_planner.html` apresenta resultados sem executar Dijkstra. O menu utiliza `trip_planner.plan_trip`.

## 8. Diferencial em relação aos requisitos obrigatórios

A consulta integrada individual é ampliada para um roteiro com múltiplos destinos, seleção automática de pacote por consumo e duração, justificativa da recomendação e análise de menor latência para cada trecho. A funcionalidade reutiliza as estruturas obrigatórias e não reimplementa os algoritmos dos colegas.

## 9. Escopo e limitações

O planejador é consultivo, recomenda um único pacote e não modifica automaticamente o pacote contratado. Os destinos duplicados são eliminados preservando a primeira ocorrência. As latências e coberturas são simuladas; não representam medições ou ofertas reais. Compra, pagamento, combinação de pacotes, otimização da ordem de visita e consulta a operadoras reais estão fora do escopo.

## 10. Critérios de aceite e testes

| Cenário | Resultado esperado |
|---|---|
| Destinos com cobertura | Analisar catálogo |
| Destino ausente na Hash | `sem_cobertura` |
| Franquia, validade ou cobertura insuficiente | Descartar pacote |
| Vários elegíveis | Aplicar desempate determinístico |
| Nenhum elegível | `sem_pacote` |
| Cliente cadastrado ou ausente | Recuperar registro ou informar ausência |
| Entrada inválida | ValueError / HTTP 400 |
| Rota existente | Caminho e latência |
| Rota inexistente | `sem_conexao`, total None |
| País ausente no Grafo | `pais_ausente`, total None |
| Grafo não configurado | `indisponivel` |
| Origem igual ao destino | Latência zero |

Testes anteriores: `test_trip_planner.py`, `test_trip_planner_routes.py` e `test_stage2_integration.py`.

Novos testes da Etapa 3:

- `tests/test_trip_planner_connectivity.py`: 7 testes unitários com simulações.
- `tests/test_trip_planner_connectivity_routes.py`: 6 testes de interface com simulações.
- `tests/test_trip_planner_graph_integration.py`: 8 testes com Grafo e Dijkstra reais, preservados na integração local.

Em 30/11/2026, foram aprovados 253 testes na feature e 312 na combinação temporária com Grafo e Dijkstra (21 novos testes do diferencial). O commit local `bd88d53` preserva a integração efetiva. Os testes HTTP passaram; a conferência visual da Etapa 3 ainda não foi registrada. A suíte deverá ser repetida após incorporar as dependências definitivas, inclusive eventuais contribuições adicionais dos colegas.

```bash
python -m unittest discover -s tests -v
python -m unittest discover -s tests -q
```

## 11. Cronograma

| Etapa | Entrega | Prazo |
|---|---|---|
| 1 | Proposta do diferencial | 20/10/2026 |
| 2 | Recomendador e clientes | 24/11/2026 |
| 3 | Grafo e conectividade | 01/12/2026 |

## 12. Decisão da equipe

**Diferencial escolhido:** Planejador Multidestinos com Recomendação Automática de Pacotes eSIM.

**Justificativa:** aplicação prática das três estruturas exigidas, com complexidade compatível com o prazo.

**Submissão:** outubro de 2026; proposta aprovada pela professora. Alternativa de reserva não definida. A distribuição formal de responsabilidades deve ser confirmada pela equipe.

## 13. Checklist

- [x] Proposta definida, submetida e aprovada.
- [x] Critérios de recomendação documentados.
- [x] Tabela Hash, Árvore B e Blueprint integrados na Etapa 2.
- [x] Cálculo e exibição de conectividade implementados.
- [x] Dijkstra integrado em ambiente temporário.
- [x] 21 novos testes do diferencial; 312 aprovados na combinação temporária.
- [x] Documentação técnica atualizada.
- [ ] Confirmar demonstração visual da Etapa 3.
- [ ] Incorporar dependências e commit de integração à feature definitiva.
- [ ] Reexecutar suíte final e abrir Pull Request para dev.

## 14. Observações

As regras da Etapa 2 foram preservadas. O resultado de 312 testes refere-se à integração temporária, não à dev. Consulte [o guia de entrega do diferencial](stage3_delivery.md) e [o guia da Etapa 2](stage2_delivery.md).
