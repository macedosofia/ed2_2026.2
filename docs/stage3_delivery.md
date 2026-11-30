# GlobalSIM — Guia de entrega da Etapa 3: diferencial

**Prazo:** 01/12/2026. **Registro de validação:** 30/11/2026.

Este guia cobre o Planejador Multidestinos, não certifica a entrega integral das demais funcionalidades da Etapa 3.

## 1. Objetivo e arquitetura

O diferencial recomenda um pacote eSIM para todos os destinos informados e calcula os caminhos de menor latência da rede simulada para cada trecho do roteiro. A cobertura, o cadastro do cliente e a conectividade são consultas distintas coordenadas pelo Planejador.

```mermaid
flowchart TD
    A[Formulário Flask] --> B[TripPlannerService.recommend]
    B --> C[CountryService / Hash]
    B --> D[ClientService / Árvore B e array]
    B --> E[PackageService / catálogo]
    B --> F[Graph / Dijkstra]
    C --> G[Resultado]
    D --> G
    E --> G
    F --> G
    G --> H[Template trip_planner.html]
```

A consulta ao cliente é opcional. A filtragem do catálogo depende da cobertura dos destinos, franquia e duração, não do resultado de Dijkstra. A Árvore B indexa posições dos registros no array; o Grafo calcula caminhos na rede, não trajetos turísticos.

## 2. Arquivos e responsabilidades

| Arquivo | Responsabilidade |
|---|---|
| `globalsim/services/trip_planner.py` | Validação, cobertura, recomendação, cliente e conectividade |
| `globalsim/routes/trip_planner.py` | GET/POST, conversão de entradas e resposta HTTP |
| `globalsim/templates/trip_planner.html` | Formulário e exibição de resultados |
| `globalsim/app.py` | Inicialização e injeção das instâncias compartilhadas |
| `globalsim/structures/graph.py` | Grafo e Dijkstra desenvolvidos pela equipe |
| `globalsim/persistence/network_json.py` | Carregamento da topologia |
| `globalsim/data/network.json` | Oito vértices e sete arestas ponderadas |
| `docs/differential.md` | Contrato, algoritmo e limitações |

## 3. Execução

Execute na raiz de uma versão que já contenha as dependências do Grafo e Dijkstra e a injeção do Grafo no Planejador. No Windows, com o ambiente virtual ativo:

```cmd
python -m pip install -r requirements.txt
python -m unittest discover -s tests -q
python -m flask --app globalsim.app run
```

Acesse http://127.0.0.1:5000/trip-planner . Finalize o servidor com Ctrl+C. A feature sem as dependências apresenta conectividade indisponível; não confundir essa versão com a integração completa.

## 4. Roteiro de demonstração

| Cenário | Origem | Destinos | Dias | GB | Resultado esperado |
|---|---|---|---:|---:|---|
| Multidestinos | BR | PT,FR,IT | 25 | 8 | Europa Plus (102); 185 ms |
| Intermediários | BR | IT | 25 | 8 | BR → PT → FR → IT; 185 ms |
| País ausente | BR | ZZ | 25 | 8 | País ausente; sem cobertura; total indisponível |
| Mesmo país | BR | BR | 10 | 3 | Latência zero |
| Cliente | BR | PT,FR,IT | 25 | 8 | Informar ID existente para exibir pacote atual e recomendação |

Para o último cenário, utilize um cliente cadastrado na base de demonstração, sem modificar dados reais. O ID 58372 usado no teste foi criado em arquivo temporário e não é garantido na base padrão.

No cenário principal, mostre os pesos 120, 40 e 25 ms. Explique que Europa Plus oferece 10 GB por 30 dias; Europa Basic não atende aos requisitos e Global oferece franquia maior. O menor caminho é calculado para cada par consecutivo, não por otimização da ordem de visita.

## 5. Evidências de testes

| Ambiente | Testes aprovados |
|---|---:|
| Etapa 2 corrigida | 240 |
| Feature do diferencial sem Grafo | 253 |
| Base do Grafo e Dijkstra | 291 |
| Combinação temporária antes dos testes reais | 304 |
| Combinação temporária após oito testes reais | 312 |

Os 21 testes próprios se dividem em sete unitários, seis da interface e oito de integração real. Na última execução combinada, foram aprovados 312 testes em 2,840 s. A verificação HTTP retornou 200 e confirmou pacote, pesos e total. A demonstração visual da Etapa 3 ainda precisa ser confirmada.

O teste conjunto usa `wraps` para observar chamadas reais de `CountryService.find`, `ClientService.find` e `Graph.dijkstra`, sem substituir sua execução. Isso comprova o acionamento dos serviços no cenário testado, juntamente com os testes existentes de suas estruturas internas. Não constitui uma prova formal de correção para todas as entradas.

## 6. Perguntas para apresentação

- **Por que três estruturas?** Hash para consulta por código de país, Árvore B para indexação de clientes, Grafo para relações e latências entre países.
- **Por que Dijkstra?** Os pesos da rede são positivos e o objetivo é minimizar a soma das latências de cada trecho.
- **O algoritmo escolhe a ordem da viagem?** Não. Preserva os destinos distintos na ordem informada.
- **Por que a cobertura não depende do Grafo?** Cobertura comercial e caminho da rede são conceitos diferentes no modelo.
- **O que acontece se um trecho falhar?** O trecho informa seu estado, os demais são preservados e não se publica um total parcial como se fosse completo.
- **O pacote do cliente muda?** Não. A recomendação é consultiva.
- **Qual a complexidade?** Para k destinos distintos, são até k consultas ao Grafo, k buscas na Hash e uma busca opcional na Árvore B. A Hash tem busca esperada constante sob distribuição e carga adequadas; a Árvore B tem altura logarítmica com grau fixo. Dijkstra com heap e acesso eficiente à adjacência tem custo usual O((V+E) log V) por trecho; o custo concreto depende das operações auxiliares do Grafo, portanto essa expressão não é uma medição da implementação. A filtragem do catálogo depende do número de pacotes e do tamanho de suas listas de países.

## 7. Entrega e dependências

- Branch publicada: `feature/differential-stage3`.
- Commits próprios: `e41a61e` (serviço), `64decbc` (interface), `922beeb` (documentação inicial da Etapa 3).
- Integração local preservada: `integration/differential-stage3`, commit `bd88d53`, sobre a base `f824bd5` de Dijkstra.
- A incorporação do Grafo e Dijkstra à dev precisa ser verificada antes de transportar o commit de integração. Não publicar a branch temporária como se fosse a feature definitiva.
- Repetir a suíte completa após incorporar as contribuições da equipe; o total poderá aumentar.
- Revisar diff, confirmar demonstração visual e abrir Pull Request com base dev. O merge depende da revisão e autorização da equipe.

## 8. Checklist do diferencial

- [x] Serviço, interface e testes com simulações.
- [x] Integração real local e oito testes adicionais.
- [x] Guia técnico e roteiro de demonstração preparados.
- [ ] Validar incorporação definitiva das dependências.
- [ ] Confirmar demonstração visual e suíte final.
- [ ] Publicar commits restantes e abrir Pull Request.

Consulte [a documentação técnica](differential.md) para os contratos e regras de negócio.
