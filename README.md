# Compgraph

A computation graph library for processing tables as streams of dictionaries.

Project from [Yandex School of Data Analysis](https://dataschool.yandex.com/).

---

A **table** is defined as `Iterable[dict[str, Any]]`. A **computation graph** is a lazily-evaluated pipeline of operations (map, reduce, sort, join) that can be run multiple times on different data sources.

```python
from compgraph.graph import Graph
from compgraph import operations

graph = (
    Graph.graph_from_iter("texts")
    .map(operations.FilterPunctuation("text"))
    .map(operations.LowerCase("text"))
    .map(operations.Split("text"))
    .sort(["text"])
    .reduce(operations.Count("count"), ["text"])
    .sort(["count", "text"])
)

result = graph.run(texts=lambda: iter(rows))
```

The graph is fully **lazy** — no data is read or computed until `.run()` is called. The same graph object can be executed on different inputs without recreation.

## Installation

```bash
pip install -e .
```

Or with [uv](https://github.com/astral-sh/uv):

```bash
uv pip install -e .
```

## Running tests

```bash
pytest tests/
```

## Project structure

```
compgraph/
├── graph.py             # Graph class: graph_from_iter, graph_from_file, map, reduce, sort, join, run
├── algorithms.py        # Ready-to-use graphs: word_count, inverted_index, pmi, yandex_maps
└── operations/
    ├── operations_base.py   # Base classes: Operation, Mapper, Reducer, Joiner
    ├── mappers.py           # FilterPunctuation, LowerCase, Split, Filter, Project, Product, ...
    ├── reducers.py          # Count, Sum, TopN, TermFrequency, FirstReducer
    ├── joiners.py           # InnerJoiner, OuterJoiner, LeftJoiner, RightJoiner
    └── external_sort.py     # External sort via subprocess (constant memory)
examples/
├── run_word_count.py
├── run_inverted_index.py
├── run_pmi.py
└── run_yandex_maps.py
```

## Algorithms

Four real-world data processing pipelines are implemented in `compgraph/algorithms.py`.

### Word Count

Count word occurrences across a text corpus.

Input: `{"doc_id": ..., "text": "..."}` rows  
Output: `{"text": "word", "count": N}` sorted by count

```python
from compgraph.algorithms import word_count_graph

graph = word_count_graph(input_stream_name="texts")
result = graph.run(texts=lambda: iter(rows))
```

### TF-IDF (Inverted Index)

For each word, return the top-3 most relevant documents by [TF-IDF](https://en.wikipedia.org/wiki/Tf%E2%80%93idf):

```
TFIDF(word_i, doc_j) = freq(word_i, doc_j) * ln(total_docs / docs_with_word_i)
```

### Pointwise Mutual Information

For each document, find the top-10 most characteristic words by [PMI](https://en.wikipedia.org/wiki/Pointwise_mutual_information):

```
pmi(word_i, doc_j) = ln(freq(word_i, doc_j) / freq(word_i, all_docs))
```

Only words longer than 4 characters that appear at least twice in the document are considered.

### Average Moving Speed (Yandex Maps)

Given Moscow road segment traversal data, compute average speed (km/h) by weekday and hour.

Uses [haversine distance](https://en.wikipedia.org/wiki/Haversine_formula) to calculate road segment lengths from coordinates.

Input: travel times table + road graph table  
Output: `{"weekday": "Mon", "hour": 9, "speed": 44.8}`

## Running examples

First, unzip the test data:

```bash
cd compgraph
tar -xzf resources/extract_me.tgz -C resources
```

Then run any example:

```bash
# Word Count
python examples/run_word_count.py -i resources/text_corpus.txt -o out_word_count.jsonl

# TF-IDF
python examples/run_inverted_index.py -i resources/text_corpus.txt -o out_tfidf.jsonl

# PMI
python examples/run_pmi.py -i resources/text_corpus.txt -o out_pmi.jsonl

# Average speed by weekday/hour
python examples/run_yandex_maps.py \
    -t resources/travel_times.txt \
    -l resources/road_graph_data.txt \
    -o out_speed.jsonl
```

Use `--help` on any script to see all options.
