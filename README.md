**DBDiver** aka explorer is a PoC LLM-based agent that uses semantic search to explore SQL databases starting from a column name.

The idea came from maintaining a large legacy project with a highly labyrinthine SQL architecture composed of multiple databases loosely connected by columns such as user or project identifiers. The main issue was that these linking columns were named inconsistently across databases, making exploration slow and error-prone. I built this agent to speed up that process by inferring semantic relationships rather than relying on exact column names. It proved useful internally, so I decided to publish it.

### Requirements 

python 3.10
uv

Run the following command to intall the required python modules

```uv sync```

### Configuration

.env define the variables used, the names are self explanatory

### Finetuning

Since the base embedding model used was failing short on the given database structure i used a simple finetuning flow to train the model to understand the semantics of the column names.

The finetuning can be achieved by configuring the examples_data.py file where some examples of similar and different columan names are labelled.
Than run the following command to start the finetuning process:

```uv run ./finetuning/tune.py```

The output model will be saved into ./finetuning/custom_embedding_model

###  How to populate vector database

To populate the vector database run the following command:
The script iterate all databases and all table names to build a vector database.

```uv run ./populate_vectors.py```

### How to use

```uv run ./search.py user_id```

Enjoy exploration  :)