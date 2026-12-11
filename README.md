# GlobalSIM — Estruturas de Dados II

Projeto acadêmico de Estruturas de Dados II do curso de Sistemas de Informação da Universidade do Estado da Bahia (UNEB).

**Repositório:** ed2_2026.2

## Equipe

- Anderson de Jesus Soledade Filho
- João Cleber Freire Ramos Pinto
- Sofia Macêdo Costa

## Sobre o projeto

O GlobalSIM é uma aplicação Web desenvolvida em Python e Flask para simular a administração de serviços internacionais de Internet móvel por eSIM.

O desenvolvimento está dividido em três etapas:

| Etapa | Estrutura | Funcionalidade principal |
|---|---|---|
| 1 | Tabela Hash | Países atendidos e cobertura |
| 2 | Árvore B | Clientes e eSIMs |
| 3 | Grafo | Rede internacional, conectividade e rotas de menor latência |

## Etapa 1 — Tabela Hash

**Entrega:** 20/10/2026

A Etapa 1 implementa:

- Página inicial.
- Cadastro de países.
- Consulta de cobertura.
- Listagem de países.
- Edição e remoção.
- Tabela Hash utilizando o dicionário nativo (`dict`) do Python.
- Persistência em JSON.
- Instrumentação da estrutura.
- Validações e tratamento de erros.
- Testes automatizados.

A implementação oficial da Etapa 1 está na pasta [`globalsim/`](globalsim/).

A Tabela Hash utiliza o `dict` do Python para armazenar os países, utilizando seus códigos internacionais como chaves. A classe `HashTable` encapsula as operações de inserção, busca, atualização e remoção, com complexidade média esperada O(1).

A instrumentação permite acompanhar a quantidade de países, buscas realizadas, buscas bem-sucedidas, buscas sem resultado, inserções, atualizações e remoções.

A base inicial já contém os oito países de demonstração. A versão final da entrega original é identificada pela tag `etapa-1-final`; a tag `etapa-1` preserva o marco anterior da equipe.

## Etapa 2 — Árvore B

**Entrega:** 24/11/2026.

A Árvore B funciona como índice dos clientes, utilizando o ID único como chave e associando cada chave à posição do registro em um array mantido em memória pelo `ClientService`.

Os registros completos são armazenados separadamente da árvore. A busca por ID percorre a Árvore B, recupera a posição correspondente e permite acessar diretamente o registro no array.

A aplicação permite cadastrar, listar e editar clientes, associar eSIMs e pacotes e gravar as alterações em JSON.

### Organização dos dados

- Árvore B: armazena IDs e posições dos registros.
- Array de clientes: armazena os registros completos.
- JSON: mantém os registros de forma persistente.
- ClientService: coordena as operações e mantém a consistência entre a árvore e o array.

Durante a inicialização, os registros são carregados do JSON para o array e seus IDs são indexados na Árvore B.

Novos clientes são acrescentados ao final do array, preservando as posições existentes. A listagem utiliza o percurso em ordem da árvore, sem reorganizar o array.

As atualizações preservam o ID e a posição do cliente, modificando apenas o registro correspondente.

Em caso de falha durante uma mutação, o serviço restaura o estado anterior da árvore, do array e das métricas.

A consulta cliente × destino combina a Árvore B, a Tabela Hash e o catálogo de pacotes. A instrumentação mostra o tamanho, a altura, o número de nós, as divisões e as buscas da árvore.

A aplicação também disponibiliza:

- Carregamento de clientes a partir de arquivos JSON.
- Base demonstrativa de 1.000 clientes gerados automaticamente.
- Busca por ID utilizando a Árvore B como índice.
- Listagem ordenada pelo percurso da árvore.
- Instrumentação da carga e das consultas.
- Planejador Multidestinos integrado à aplicação Flask.
- Testes automatizados de estruturas, serviços, persistência e rotas.

A base demonstrativa está disponível em [`globalsim/data/clients.demo.json`](globalsim/data/clients.demo.json).

O gerador determinístico está em [`scripts/generate_clients_demo.py`](scripts/generate_clients_demo.py), e seu funcionamento é explicado na [documentação da base demonstrativa](docs/client_seed.md).

Para carregar os 1.000 clientes e exercitar a persistência sem alterar os dados do repositório, use a execução com a base demonstrativa abaixo.

## Como executar

Requer Python 3.10 ou superior.

Na raiz do repositório:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Para apresentar a entrega final, inicie o sistema com cópias locais das bases demonstrativas:

```bash
demo_dir="$(mktemp -d)"
cp globalsim/data/countries.demo.json "$demo_dir/countries.json"
cp globalsim/data/clients.demo.json "$demo_dir/clients.json"

python -m flask --app "globalsim.app:create_app({'COUNTRIES_PATH': '$demo_dir/countries.json', 'CLIENTS_PATH': '$demo_dir/clients.json'})" run
```

Ao reiniciar para mostrar a persistência, reutilize o mesmo `demo_dir` e repita apenas o comando do Flask. Para usar os arquivos padrão, execute `python -m flask --app globalsim.app:create_app run`. Na primeira execução com essa configuração, a base de clientes começa vazia.

Abra [http://127.0.0.1:5000](http://127.0.0.1:5000). Use o menu ou acesse os caminhos abaixo pelo navegador.

| Recurso | Caminho |
|---|---|
| Países e consulta de cobertura | `/countries` e `/coverage` |
| Instrumentação da Tabela Hash | `/instrumentation` |
| Clientes, busca e edição | `/clients` |
| Consulta cliente × país | `/clients/coverage` |
| Consulta integrada de conectividade | `/connectivity` |
| Visualização da rede | `/network` |
| Instrumentação da Árvore B | `/clients/instrumentation` |
| Planejador Multidestinos | `/trip-planner` |

## Como executar os testes

Com o ambiente virtual ativado, na raiz do repositório:

```bash
python -m unittest discover -s tests -v
python -m unittest discover -s tests -q
```

A suíte cobre as três etapas, incluindo persistência, busca por ID na Árvore B, carregamento da rede, BFS, DFS, Dijkstra, consulta integrada e geração da imagem do grafo.

## Diferencial da equipe

O **Planejador Multidestinos com Recomendação Automática de Pacotes eSIM** está disponível na aplicação principal.

Ele consulta a cobertura dos destinos e recomenda um pacote que atenda ao roteiro, à duração e ao consumo estimado.

A seleção prioriza:

1. Menor franquia de dados suficiente.
2. Menor validade excedente.
3. Menor código identificador, em caso de empate.

Com um ID de cliente, a tela mostra o eSIM e o pacote atual para comparação com a recomendação.

O Planejador reutiliza os serviços de países, clientes e pacotes existentes na aplicação, integrando consultas à Tabela Hash e à Árvore B.

A proposta foi aprovada pela professora.

## Etapa 3 — Grafo

**Entrega:** 01/12/2026.

O [grafo não direcionado](globalsim/structures/graph.py) carrega os países e as conexões de [network.json](globalsim/data/network.json). Os vértices são códigos de países e os pesos são latências simuladas em milissegundos. O igraph armazena o grafo e fornece seus vizinhos. A implementação da equipe usa uma fila para BFS, uma pilha para DFS e uma fila de prioridade para Dijkstra.

Na [consulta integrada](globalsim/services/connectivity.py), a Árvore B localiza o cliente, a Tabela Hash consulta a cobertura do destino e o catálogo fornece o pacote. Dijkstra calcula a rota de menor latência quando origem e destino existem no grafo. A aplicação mostra o caminho e o total em milissegundos, e destaca a rota na visualização gerada com igraph e Matplotlib. A tela distingue a disponibilidade de uma rota na infraestrutura da cobertura comercial e da inclusão do país no pacote.

### Roteiro de apresentação

1. Em `/countries` e `/coverage`, liste os países, consulte `IT` e mostre cadastro, alteração e remoção de um país de teste. Use `/instrumentation` para mostrar as métricas da Tabela Hash.
2. Em `/clients`, mostre a carga dos 1.000 clientes. Busque pelo ID `1`, explique a consulta à Árvore B e abra `/clients/instrumentation` para observar a altura, os nós e as divisões. Para demonstrar persistência, cadastre ou edite um cliente na cópia da base e repita a busca após reiniciar o servidor.
3. Abra `/network` para apresentar os países, as conexões e seus pesos. Em [Consulta de conectividade](http://127.0.0.1:5000/connectivity?client_id=1&origin=BR&destination=IT), use o cliente `1`, origem `BR` e destino `IT`. O caminho esperado é **BR → PT → FR → IT**, com **185 ms**, acompanhado da imagem da rota destacada. Troque o destino para `DE` para mostrar o tratamento de um país ausente da rede.

Para demonstrar os algoritmos em outra janela do terminal, ative o mesmo ambiente virtual e execute `python -m flask --app globalsim.app:create_app shell`. A rede padrão é suficiente para o exemplo:

```python
from flask import current_app

graph = current_app.extensions["graph"]
graph.bfs("BR")            # Países alcançáveis em ordem de distância em conexões
graph.dfs("BR")            # Países alcançáveis na ordem da busca em profundidade
graph.bfs("BR", "IT")      # Caminho com menos conexões e sua contagem
graph.dfs("BR", "IT")      # Primeiro caminho encontrado pela busca em profundidade
graph.dijkstra("BR", "IT") # Caminho de menor latência e 185 ms
```

Na base padrão, há um único caminho simples entre cada par de países. Para demonstrar a diferença entre BFS e Dijkstra, adicione apenas em memória a conexão `graph.add_edge("BR", "FR", 200)` e consulte `BR → FR` novamente. A BFS escolhe a conexão direta. Dijkstra passa por `PT`, somando 160 ms.

## Documentação

- [Etapa 2 — checklist do enunciado, arquitetura e roteiro de demonstração](docs/stage2_delivery.md)
- [Base demonstrativa de 1.000 clientes](docs/client_seed.md)
- [Gerenciamento Web de clientes](docs/client_web.md)
- [Contratos dos serviços](docs/contracts.md)
- [Descrição do diferencial](docs/differential.md)
- [Documentação histórica da Etapa 1](globalsim/README.md)
- [Checklist e roteiro da primeira entrega](docs/delivery_1.md)
