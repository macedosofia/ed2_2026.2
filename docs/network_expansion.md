# Simulador Inteligente de Expansão da Rede Internacional

## 1. Apresentação

O Simulador Inteligente de Expansão da Rede Internacional é
um diferencial desenvolvido para o sistema GlobalSIM, no
contexto da disciplina de Estrutura de Dados II.

A funcionalidade consiste em uma ferramenta de apoio à
tomada de decisões sobre a expansão da infraestrutura
internacional da GlobalSIM.

O sistema permite simular novas conexões entre países,
atribuir latências estimadas, comparar diferentes cenários
e recomendar a proposta que apresenta os melhores
resultados de desempenho e conectividade.

As simulações são realizadas sem modificar a infraestrutura
original da aplicação.

## 2. Objetivos

- Simular novas conexões entre países.
- Utilizar o Grafo ponderado existente no GlobalSIM.
- Reutilizar o algoritmo de Dijkstra.
- Calcular os menores caminhos entre os países.
- Comparar a rede original com as redes expandidas.
- Identificar reduções de latência.
- Identificar ganhos de conectividade.
- Classificar diferentes propostas de expansão.
- Recomendar a alternativa mais vantajosa.
- Apresentar os resultados através de uma interface web.
- Preservar a integridade dos dados originais.

## 3. Estruturas de dados utilizadas

### 3.1. Grafo ponderado não direcionado

A infraestrutura internacional é representada por um
Grafo ponderado não direcionado.

Cada vértice representa um país.

Cada aresta representa uma conexão internacional entre
dois países.

O peso de cada aresta representa a latência da conexão,
expressa em milissegundos.

Por se tratar de um Grafo não direcionado, uma conexão
entre dois países pode ser percorrida nos dois sentidos.

O simulador utiliza a implementação existente na classe
Graph, localizada em:

    globalsim/structures/graph.py

Não foi desenvolvida uma nova implementação de Grafo.

O serviço reutiliza os métodos públicos:

- vertices()
- edges()
- add_vertex()
- add_edge()
- has_vertex()
- has_edge()
- dijkstra()

### 3.2. Algoritmo de Dijkstra

O algoritmo de Dijkstra é utilizado para determinar
os caminhos de menor latência entre os países.

Diferentemente de uma busca que considera somente a
quantidade de conexões, o Dijkstra considera os pesos
das arestas.

Uma rota com mais conexões pode apresentar uma latência
total menor que uma rota com menos conexões.

O simulador reutiliza o método Graph.dijkstra(),
implementado anteriormente pela equipe.

O resultado de cada consulta contém:

- caminho: sequência dos vértices percorridos;
- latencia_total: soma dos pesos do menor caminho.

Quando não existe um caminho entre dois países,
o método retorna None.

Os pesos positivos das conexões atendem às condições
necessárias para a utilização do algoritmo de Dijkstra.

### 3.3. Tabela Hash

A Tabela Hash é utilizada indiretamente através do
CountryService.

O simulador consulta os países utilizando:

    CountryService.find(codigo)

Essa operação permite recuperar os nomes dos países
associados aos códigos presentes no Grafo.

A Tabela Hash auxilia na apresentação dos dados,
enquanto o Grafo permanece responsável pela
representação da infraestrutura e pelos caminhos.

A implementação da Tabela Hash não foi modificada.

### 3.4. Estruturas auxiliares

Listas, conjuntos, tuplas e dicionários são utilizados
como estruturas auxiliares para:

- Armazenar as propostas recebidas.
- Identificar propostas duplicadas.
- Armazenar os resultados do Dijkstra.
- Organizar os indicadores de desempenho.
- Representar os resultados das simulações.
- Construir o ranking.

Essas estruturas não substituem o Grafo nem o algoritmo
de Dijkstra.

A principal estrutura de dados do diferencial é o Grafo.

## 4. Arquitetura da implementação

A implementação foi organizada em camadas, mantendo
a separação entre processamento, interface e dados.

### 4.1. Camada de serviço

Arquivo:

    globalsim/services/network_expansion.py

Classe:

    NetworkExpansionService

Responsabilidades:

- Validar propostas.
- Clonar o Grafo original.
- Executar as simulações.
- Calcular os menores caminhos.
- Calcular indicadores.
- Comparar cenários.
- Classificar propostas.
- Recomendar uma expansão.

### 4.2. Camada de rotas

Arquivo:

    globalsim/routes/network_expansion.py

Responsabilidades:

- Receber requisições HTTP.
- Interpretar os dados do formulário.
- Consultar o serviço de expansão.
- Consultar os nomes dos países.
- Preparar o posicionamento visual dos vértices.
- Renderizar os resultados.
- Apresentar mensagens de validação.

### 4.3. Camada de apresentação

Arquivos:

    globalsim/templates/network_expansion.html
    globalsim/templates/_network_expansion_graph.html
    globalsim/templates/_network_expansion_results.html
    globalsim/static/css/network_expansion.css
    globalsim/static/js/network_expansion.js

A interface foi desenvolvida utilizando:

- HTML;
- Jinja;
- CSS;
- JavaScript;
- SVG.

O JavaScript é utilizado para controlar os campos
dinâmicos do formulário.

Os cálculos dos menores caminhos e dos indicadores
permanecem exclusivamente na camada de serviço Python.

### 4.4. Integração com Flask

O serviço é registrado no create_app() através de:

    app.extensions["network_expansion"]

O Grafo utilizado é a mesma instância compartilhada
pela aplicação:

    app.extensions["graph"]

O Blueprint disponibiliza a rota:

    /network-expansion

O acesso ao simulador também está disponível no menu
principal do GlobalSIM.

### 4.5. Fluxo da arquitetura

    Interface web
          |
          v
    Blueprint Flask
          |
          v
    NetworkExpansionService
          |
          v
    Graph
          |
          v
    Dijkstra
          |
          v
    Métricas e ranking
          |
          v
    Apresentação dos resultados

## 5. Interface pública do serviço

### 5.1. get_original_network()

Retorna os vértices, as arestas e os indicadores
da infraestrutura original.

É utilizado principalmente durante o carregamento
inicial da página.

### 5.2. simulate(origin, destination, weight)

Executa uma simulação individual.

Recebe:

- Código do país de origem.
- Código do país de destino.
- Latência estimada da nova conexão.

Retorna:

- Proposta simulada.
- Topologia original.
- Topologia expandida.
- Indicadores originais.
- Indicadores expandidos.
- Comparação entre os cenários.
- Identificação de benefícios.

### 5.3. compare_proposals(proposals)

Recebe uma coleção de propostas de expansão.

Valida todas as propostas antes de iniciar os cálculos.

Calcula os indicadores originais uma única vez.

Executa cada proposta de maneira independente.

Retorna:

- Cenário original.
- Ranking das propostas.
- Proposta recomendada, quando houver benefício.

## 6. Funcionamento do algoritmo

### 6.1. Validação das propostas

Cada proposta deve conter:

- País de origem.
- País de destino.
- Latência estimada.

São aplicadas as seguintes regras:

1. Os códigos devem ser válidos.
2. Os países devem existir no Grafo.
3. Origem e destino devem ser diferentes.
4. A latência deve ser um número inteiro positivo.
5. A conexão não pode existir na rede original.
6. Propostas duplicadas não são permitidas.
7. Conexões invertidas também são consideradas duplicadas.
8. Deve existir pelo menos uma proposta.
9. São permitidas até 20 propostas por comparação.

Por exemplo, BR-IT e IT-BR representam a mesma conexão
em um Grafo não direcionado, mesmo quando são informados
pesos diferentes.

### 6.2. Clonagem independente do Grafo

Antes de inserir uma nova conexão, o sistema cria
uma nova instância da classe Graph.

Os vértices e as arestas existentes são copiados
utilizando exclusivamente os métodos públicos
da estrutura.

A proposta é adicionada somente ao Grafo clonado.

O Grafo original permanece intacto.

Cada proposta possui sua própria cópia da infraestrutura,
garantindo que as expansões não sejam acumuladas.

### 6.3. Cálculo dos menores caminhos

O sistema organiza os vértices e gera todas as
combinações de dois países distintos.

A quantidade de pares é dada por:

    P = V * (V - 1) / 2

Onde:

- V representa a quantidade de vértices.
- P representa a quantidade de pares distintos.

O algoritmo de Dijkstra é executado uma vez para
cada par em cada cenário.

Como o Grafo não é direcionado, não é necessário
calcular separadamente BR-IT e IT-BR.

Os resultados dos caminhos inalcançáveis são
representados por None.

### 6.4. Comparação dos cenários

Os resultados da infraestrutura original são
comparados com os resultados da infraestrutura
expandida.

O sistema identifica:

- Pares que tiveram redução de latência.
- Pares anteriormente inalcançáveis que passaram
  a possuir conectividade.
- Pares que não apresentaram alterações.

A comparação preserva os caminhos anteriores
e posteriores para apresentação na interface.

### 6.5. Pseudocódigo

    FUNCAO comparar_propostas(propostas):

        validar todas as propostas

        distancias_originais =
            calcular_dijkstra_para_todos_os_pares(grafo)

        metricas_originais =
            calcular_metricas(distancias_originais)

        resultados = lista vazia

        PARA cada proposta:

            grafo_expandido = clonar(grafo_original)

            adicionar nova conexao ao grafo_expandido

            distancias_expandidas =
                calcular_dijkstra_para_todos_os_pares(
                    grafo_expandido
                )

            metricas_expandidas =
                calcular_metricas(distancias_expandidas)

            comparacao =
                comparar_distancias(
                    distancias_originais,
                    distancias_expandidas
                )

            adicionar resultado a lista

        ordenar resultados pelos criterios de ranking

        SE primeiro resultado apresenta beneficio:

            recomendar primeira proposta

        SENAO:

            nao recomendar nenhuma proposta

        retornar resultados

## 7. Indicadores de desempenho

### 7.1. Pares distintos

Quantidade total de combinações entre dois países
diferentes da rede.

    P = V * (V - 1) / 2

### 7.2. Pares alcançáveis

Quantidade de pares para os quais existe pelo menos
um caminho.

### 7.3. Pares inalcançáveis

Quantidade de pares que não possuem um caminho.

    Inalcancaveis = Total de pares - Alcancaveis

### 7.4. Latência acumulada

Soma das latências dos menores caminhos entre todos
os pares alcançáveis.

    L_total = soma das latencias dos menores caminhos

Esse indicador representa a soma das distâncias
calculadas, e não o tráfego real da infraestrutura.

### 7.5. Latência média

Média das latências dos menores caminhos entre
os pares alcançáveis.

    L_media = L_total / Pares alcancaveis

Quando não existem pares alcançáveis, a média
é considerada indisponível.

### 7.6. Latência máxima

Maior latência encontrada entre os menores caminhos
dos pares alcançáveis.

Quando não existem pares alcançáveis, a latência
máxima é considerada indisponível.

### 7.7. Redução acumulada

Soma das diferenças entre as latências anteriores
e posteriores dos pares alcançáveis nos dois cenários.

    R_total = soma(L_original - L_expandida)

Somente pares comparáveis são considerados.

### 7.8. Redução percentual

Percentual de redução acumulada em relação à
latência original dos pares comparáveis.

    R_percentual =
        (R_total / L_original_comparavel) * 100

Quando não existe uma base de comparação positiva,
o percentual é considerado indisponível.

### 7.9. Redução média por par comparável

    R_media = R_total / Pares comparaveis

Quando não existem pares comparáveis, a redução
média é considerada indisponível.

### 7.10. Pares beneficiados

Quantidade de pares que apresentaram redução
na latência do menor caminho.

### 7.11. Ganho de conectividade

Quantidade de pares anteriormente inalcançáveis
que passaram a possuir um caminho.

Esse indicador é analisado separadamente da
redução de latência.

### 7.12. Interpretação de redes desconectadas

Uma expansão pode aumentar a quantidade de pares
alcançáveis e, consequentemente, aumentar a soma,
a média ou a maior latência observada.

Esse aumento não significa necessariamente uma
piora da infraestrutura.

Por esse motivo, a redução de latência considera
somente os pares alcançáveis nos dois cenários,
enquanto o ganho de conectividade é avaliado
separadamente.

## 8. Sistema de classificação e recomendação

As propostas são ordenadas de acordo com os
seguintes critérios:

| Prioridade | Critério | Ordenação |
|---|---|---|
| 1 | Ganho de conectividade | Decrescente |
| 2 | Redução acumulada de latência | Decrescente |
| 3 | Pares com latência reduzida | Decrescente |
| 4 | Latência máxima | Crescente |
| 5 | Código de origem | Alfabética |
| 6 | Código de destino | Alfabética |
| 7 | Peso da proposta | Crescente |

A prioridade de ganho de conectividade representa
a importância de conectar regiões anteriormente
inalcançáveis.

A redução acumulada representa a melhoria geral
nos menores caminhos comparáveis.

A ordenação final pelos códigos dos países e pelo
peso garante um resultado determinístico.

Como propostas com os mesmos extremos são rejeitadas,
o peso funciona como um critério complementar da
chave de ordenação.

Caso nenhuma proposta apresente redução de latência
ou ganho de conectividade, o sistema não realiza
uma recomendação positiva.

A recomendação considera exclusivamente os indicadores
de desempenho e conectividade definidos pelo sistema.

Não representa uma avaliação financeira ou uma análise
de retorno sobre investimentos.

## 9. Complexidade computacional

Considere:

- V: quantidade de vértices;
- E: quantidade de arestas originais;
- K: quantidade de propostas;
- P: quantidade de pares distintos;
- D(V, E): custo de uma chamada ao Graph.dijkstra();
- C(V, E): custo de clonagem do Grafo.

### 9.1. Quantidade de pares

    P = V * (V - 1) / 2

Portanto:

    P = Theta(V²)

### 9.2. Complexidade do Dijkstra

Em uma implementação convencional com lista de
adjacência e fila de prioridade binária, o Dijkstra
possui complexidade:

    O((V + E) log V)

Entretanto, o método utilizado pelo GlobalSIM
não executa somente o algoritmo de Dijkstra.

A implementação Graph.dijkstra() também realiza:

- Normalização dos códigos.
- Verificação da existência dos vértices.
- Localização dos vértices.
- Verificação da conectividade com subcomponent().
- Recuperação do menor caminho.
- Recuperação das arestas do caminho.
- Soma dos pesos.

A biblioteca igraph é responsável pelas operações
internas do Grafo.

Por esse motivo, o custo completo da chamada é
representado por D(V, E), incluindo essas operações
auxiliares.

A complexidade convencional do Dijkstra é uma
referência teórica, não uma garantia isolada sobre
todos os detalhes internos da biblioteca.

### 9.3. Clonagem do Grafo

A clonagem percorre todos os vértices e todas as
arestas existentes.

São realizadas V chamadas a add_vertex() e E
chamadas a add_edge().

Entretanto, esses métodos também realizam validações
e consultas internas.

Portanto, o custo completo da clonagem é representado
por C(V, E).

A simples enumeração dos elementos possui custo
O(V + E), mas as inserções e suas validações devem
ser consideradas no custo total.

### 9.4. Cálculo de todos os pares

O sistema executa P chamadas ao Dijkstra para
calcular os menores caminhos de cada cenário.

O custo dominante dessa etapa é:

    O(P * D(V, E))

Como P = Theta(V²):

    O(V² * D(V, E))

A ordenação inicial dos vértices também possui
custo O(V log V).

### 9.5. Cálculo das métricas

O cálculo dos indicadores percorre os resultados
dos pares distintos.

Complexidade:

    O(P) = O(V²)

A comparação entre os cenários também percorre
os pares distintos:

    O(P) = O(V²)

### 9.6. Ordenação das propostas

A classificação utiliza a função sorted() do Python,
com uma chave composta por uma quantidade constante
de indicadores.

Para K propostas, a ordenação possui complexidade:

    O(K log K)

### 9.7. Complexidade total

A rede original é calculada uma única vez.

Cada proposta possui uma cópia independente do Grafo
e acrescenta uma nova aresta.

Desconsiderando os custos menores de interpretação
do formulário e renderização da interface, o custo
do núcleo de simulação pode ser representado por:

    O(
        P * D(V, E)
        + K * C(V, E)
        + K * P * D(V, E + 1)
        + (K + 1) * (P + V log V)
        + K log K
    )

A validação também realiza consultas ao Grafo para
cada proposta. Esses custos dependem dos métodos
has_vertex() e has_edge() da implementação existente.

Considerando uma simplificação teórica na qual
a clonagem é linear e o Dijkstra segue a
implementação convencional com fila de prioridade:

    O(
        (K + 1) * V² * (V + E) * log V
        + K * (V + E)
        + K log K
    )

Essa expressão é um modelo teórico simplificado.

Não deve ser interpretada como uma garantia exata
da complexidade interna da biblioteca igraph.

### 9.8. Complexidade espacial

Cada resultado do Dijkstra pode armazenar um caminho
com até V vértices.

Como existem P pares distintos, o armazenamento de
todos os caminhos de um cenário possui limite:

    O(P * V) = O(V³)

O simulador conserva os resultados detalhados
dos caminhos beneficiados de cada proposta.

No pior caso, o armazenamento dos caminhos
pode alcançar:

    O((K + 1) * V³)

Também são armazenadas representações dos vértices,
arestas, indicadores e propostas.

O limite de 20 propostas ajuda a controlar o volume
de processamento e armazenamento por comparação.

## 10. Otimização dos cálculos

A infraestrutura original é utilizada como referência
para todas as propostas.

Em vez de recalcular os menores caminhos originais
para cada simulação, o sistema calcula esses resultados
uma única vez e os reutiliza.

Sem reutilização:

    Chamadas = 2 * K * P

Com reutilização:

    Chamadas = (K + 1) * P

Para a rede atual:

    V = 8
    P = 28

| Propostas | Sem reutilização | Com reutilização |
|---:|---:|---:|
| 1 | 56 | 56 |
| 2 | 112 | 84 |
| 4 | 224 | 140 |
| 10 | 560 | 308 |
| 20 | 1120 | 588 |

Com quatro propostas, a implementação evita
84 chamadas ao Dijkstra.

Isso representa uma redução de 37,5% na quantidade
de chamadas em relação à estratégia sem reutilização.

Com vinte propostas, a redução chega a 47,5%.

Esses percentuais representam a economia na quantidade
de chamadas, e não uma medição direta do tempo
de execução.

## 11. Estudo de caso: rede GlobalSIM

A infraestrutura original utilizada nos testes
possui oito países e sete conexões.

### 11.1. Países

| Código | País |
|---|---|
| BR | Brasil |
| PT | Portugal |
| ES | Espanha |
| FR | França |
| IT | Itália |
| US | Estados Unidos |
| CA | Canadá |
| JP | Japão |

### 11.2. Conexões originais

| Origem | Destino | Latência |
|---|---|---:|
| BR | US | 80 ms |
| BR | PT | 120 ms |
| PT | ES | 30 ms |
| PT | FR | 40 ms |
| FR | IT | 25 ms |
| US | CA | 20 ms |
| CA | JP | 110 ms |

### 11.3. Indicadores originais

| Indicador | Valor |
|---|---:|
| Vértices | 8 |
| Arestas | 7 |
| Pares distintos | 28 |
| Pares alcançáveis | 28 |
| Pares inalcançáveis | 0 |
| Latência acumulada | 4995 ms |
| Latência média | 178,39 ms |
| Latência máxima | 395 ms |

## 12. Resultados experimentais

Foi realizada uma comparação de quatro propostas
de expansão no navegador.

Todas as propostas receberam latência de 90 ms.

| Posição | Proposta | Redução acumulada | Redução percentual | Pares beneficiados |
|---:|---|---:|---:|---:|
| 1 | BR-FR | 560 ms | 11,21% | 8 |
| 2 | BR-IT | 560 ms | 11,21% | 8 |
| 3 | BR-ES | 240 ms | 4,80% | 4 |
| 4 | BR-CA | 100 ms | 2,00% | 10 |

Nenhuma proposta apresentou novos pares alcançáveis,
pois a infraestrutura original já estava conectada.

### 12.1. Comparação das latências

| Cenário | Acumulada | Média | Máxima |
|---|---:|---:|---:|
| Original | 4995 ms | 178,39 ms | 395 ms |
| BR-FR | 4435 ms | 158,39 ms | 360 ms |
| BR-IT | 4435 ms | 158,39 ms | 360 ms |
| BR-ES | 4755 ms | 169,82 ms | 395 ms |
| BR-CA | 4895 ms | 174,82 ms | 385 ms |

### 12.2. Análise da proposta recomendada

As propostas BR-FR e BR-IT apresentaram os mesmos
indicadores utilizados na classificação.

Ambas reduziram a latência acumulada em 560 ms
e beneficiaram oito pares de países.

Também apresentaram a mesma latência máxima.

O critério de desempate pelos códigos dos países
posicionou BR-FR em primeiro lugar.

Portanto, BR-FR foi recomendada pelo sistema.

Isso não significa que BR-IT seja tecnicamente inferior
segundo os indicadores de classificação utilizados.

### 12.3. Exemplo de caminho beneficiado

Considere a proposta de expansão BR-IT com 90 ms.

Antes da expansão:

    BR -> PT -> FR -> IT

Latência:

    120 + 40 + 25 = 185 ms

Após a expansão:

    BR -> IT

Latência:

    90 ms

Redução:

    185 - 90 = 95 ms

Esse resultado demonstra a aplicação do algoritmo
de Dijkstra na avaliação da infraestrutura.

### 12.4. Quantidade de pares versus redução acumulada

A proposta BR-CA beneficiou dez pares, enquanto
BR-FR beneficiou oito pares.

Entretanto:

    BR-CA = 10 pares * 10 ms = 100 ms

    BR-FR = 8 pares * 70 ms = 560 ms

Como a redução acumulada possui prioridade sobre
a quantidade de pares beneficiados, BR-FR recebeu
uma classificação superior.

## 13. Visualização gráfica

A interface apresenta:

- Formulário dinâmico para até 20 propostas.
- Indicadores da infraestrutura original.
- Representação gráfica do Grafo original.
- Representação gráfica de cada expansão.
- Destaque visual das novas conexões.
- Pesos das arestas.
- Ranking das propostas.
- Recomendação automática.
- Gráficos comparativos de latência.
- Tabela dos caminhos beneficiados.
- Tabela dos novos caminhos alcançáveis.

O posicionamento dos vértices utiliza uma distribuição
circular calculada dinamicamente.

Os mesmos vértices permanecem nas mesmas posições
entre a rede original e as redes expandidas.

Todos os valores apresentados são provenientes
dos resultados retornados pelo serviço.

Não existem resultados de simulação fixados
na interface.

## 14. Rotas HTTP

| Método | Rota | Responsabilidade |
|---|---|---|
| GET | /network-expansion | Exibir a página e a rede original |
| POST | /network-expansion | Receber e comparar propostas |

Respostas:

- HTTP 200: página ou simulação processada com sucesso.
- HTTP 400: proposta inválida ou formulário inconsistente.

## 15. Integridade dos dados

O simulador não altera a infraestrutura original.

As novas conexões são adicionadas somente às
cópias temporárias do Grafo.

O arquivo network.json não recebe as conexões
propostas durante a simulação.

Também não são realizadas alterações persistentes
nos dados dos países, clientes ou pacotes.

As funcionalidades existentes do GlobalSIM,
incluindo o Planejador Multidestinos, foram preservadas.

As alterações nos arquivos compartilhados ficaram
restritas às inclusões necessárias para registrar
o novo serviço, o Blueprint e o link de navegação.

## 16. Testes automatizados

Foram desenvolvidos testes unitários e testes
de integração das rotas Flask.

Arquivos:

    tests/test_network_expansion.py
    tests/test_network_expansion_routes.py

### 16.1. Cobertura funcional dos testes

Os testes verificam:

- Clonagem independente do Grafo.
- Validação de códigos.
- Validação de latências.
- Rejeição de conexões existentes.
- Rejeição de propostas duplicadas.
- Limite de propostas.
- Cálculo dos menores caminhos.
- Redes conectadas e desconectadas.
- Cálculo dos indicadores.
- Comparação dos cenários.
- Critérios de classificação.
- Desempate determinístico.
- Ausência de recomendação sem benefício.
- Preservação da infraestrutura original.
- Preservação dos arquivos JSON.
- Requisições GET e POST.
- Consulta dos países pela Tabela Hash.
- Renderização dos grafos.
- Disponibilidade dos arquivos estáticos.
- Apresentação dos caminhos beneficiados.
- Registro automático do serviço no Flask.
- Disponibilidade do simulador no menu principal.

### 16.2. Evolução da suíte de testes

| Etapa | Testes aprovados |
|---|---:|
| Projeto original | 355 |
| Clonagem | 362 |
| Validação | 374 |
| Menores caminhos | 381 |
| Métricas | 389 |
| Simulação | 396 |
| Ranking | 405 |
| Consulta da rede | 408 |
| Blueprint Flask | 419 |
| Formulário dinâmico | 423 |
| Visualização gráfica | 427 |
| Indicadores comparativos | 432 |
| Integração definitiva | 434 |

### 16.3. Resultado registrado

    Ran 434 tests in 5.735s

    OK

Total:

- 355 testes originais preservados.
- 53 testes unitários do serviço de expansão.
- 26 testes das rotas e integração.
- 79 novos testes.
- 434 testes aprovados.
- Nenhuma falha registrada.

O crescimento da quantidade de testes foi de
aproximadamente 22,25%.

O tempo informado corresponde a uma execução
realizada no ambiente local de desenvolvimento.

Não representa uma medição isolada de desempenho
do algoritmo.

### 16.4. Executar os testes unitários

    python -m unittest discover -s tests -p "test_network_expansion.py" -v

### 16.5. Executar os testes das rotas

    python -m unittest discover -s tests -p "test_network_expansion_routes.py" -v

### 16.6. Executar toda a suíte

    python -m unittest discover -s tests -q

## 17. Como utilizar

Na raiz do projeto, com o ambiente virtual ativo,
execute:

    python -m flask --app globalsim.app run

Acesse:

    http://127.0.0.1:5000/network-expansion

Também é possível acessar o simulador através
do menu principal da aplicação.

Procedimento:

1. Selecionar o país de origem.
2. Selecionar o país de destino.
3. Informar a latência estimada.
4. Adicionar outras propostas, se necessário.
5. Selecionar Comparar propostas.
6. Analisar o ranking.
7. Consultar os indicadores.
8. Visualizar os grafos expandidos.
9. Analisar os caminhos beneficiados.

As propostas não são incorporadas permanentemente
à infraestrutura.

## 18. Limitações e possibilidades futuras

O simulador possui as seguintes características
e limitações:

- Cada proposta representa a inclusão de uma aresta.
- As propostas são avaliadas independentemente.
- São permitidas até 20 propostas por comparação.
- A latência informada é estimada.
- O sistema não realiza medições reais de tráfego.
- O sistema não considera custos financeiros.
- Não são avaliadas expansões cumulativas.
- Redes muito grandes podem aumentar o tempo
  de processamento.
- O posicionamento circular pode produzir
  sobreposição de rótulos em grafos densos.

Possíveis evoluções futuras:

- Avaliação de múltiplas conexões simultâneas
  em um mesmo cenário.
- Inclusão de custos estimados de implementação.
- Análise de redundância da infraestrutura.
- Simulação de falhas de conexões.
- Otimização para redes maiores.
- Exportação dos resultados das simulações.
- Comparação de diferentes estratégias de expansão.

Essas possibilidades não fazem parte da
implementação atual.

## 19. Histórico de desenvolvimento

A funcionalidade foi desenvolvida na branch:

    feature/network-expansion

Commits de implementação:

| Commit | Descrição |
|---|---|
| c45327c | Clonagem independente do Grafo |
| bc2c536 | Validação das propostas |
| 9918876 | Cálculo dos menores caminhos |
| e6a297b | Cálculo e comparação das métricas |
| 1079cc0 | Simulação independente |
| aa08dcf | Comparação e ranking |
| 685b336 | Consulta da rede original |
| 53951ac | Blueprint Flask e testes das rotas |
| b93d055 | Formulário dinâmico |
| d34c794 | Visualização dos grafos |
| 13efb39 | Indicadores e caminhos beneficiados |
| b7cbf2a | Integração definitiva com GlobalSIM |

O desenvolvimento foi realizado de forma incremental,
com execução de testes automatizados entre as etapas.

## 20. Conclusão

O Simulador Inteligente de Expansão da Rede Internacional
amplia as funcionalidades do GlobalSIM ao transformar
a representação da infraestrutura em uma ferramenta
de apoio à tomada de decisões.

A utilização do Grafo ponderado e do algoritmo de
Dijkstra permite avaliar o impacto de novas conexões
sobre os menores caminhos da rede.

A comparação de diferentes cenários permite identificar
melhorias de desempenho, ganhos de conectividade
e propostas mais vantajosas.

A implementação demonstra a aplicação prática das
estruturas de dados e dos algoritmos estudados na
disciplina de Estrutura de Dados II.

A arquitetura preserva a infraestrutura original,
reutiliza as estruturas existentes, mantém as
funcionalidades anteriores e apresenta os resultados
de maneira acessível através da interface web.
