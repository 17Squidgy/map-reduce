# Compgraph library

Библиотека для построения и исполнения вычислительных графов над таблицами, представляемыми как последовательность словарей (`Iterable[dict]`). Граф описывается как цепочка операций (`map`, `reduce`, `sort`, `join`) и может многократно запускаться на разных источниках данных.

Пример простого графа, который считает количество вхождений слов:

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

## Установка

Из корня репозитория с задачами (`09.2.HW2/tasks`):

    # окружение shad_env уже активировано
    (shad_env)$ uv pip install -e compgraph --force-reinstall

После установки пакет `compgraph` доступен в Python:

    import compgraph
    from compgraph.algorithms import word_count_graph

## Запуск тестов

Все тесты библиотеки находятся в пакете `compgraph/tests` и запускаются из корня задач (`09.2.HW2/tasks`):

    (shad_env)$ pytest compgraph

## Примеры использования

Готовые графы находятся в `compgraph/algorithms.py`:

- `word_count_graph` — подсчёт количества вхождений слов;
- `inverted_index_graph` — инвертированный индекс с TF-IDF;
- `pmi_graph` — топ слов по pointwise mutual information;
- `yandex_maps_graph` — средняя скорость движения по городу по дням недели и часам.

Пример использования алгоритма Word Count в коде:

    from compgraph.algorithms import word_count_graph

    rows = [
        {"doc_id": 1, "text": "hello world"},
        {"doc_id": 2, "text": "hello little world"},
    ]

    graph = word_count_graph(input_stream_name="texts")
    result = graph.run(texts=lambda: iter(rows))

    for row in result:
        print(row)

В папке `compgraph/examples/` находятся скрипты командной строки, демонстрирующие запуск этих графов на данных из `compgraph/resources/`. Их можно использовать как примеры использования библиотеки.

## Запуск примеров

Перед запуском примеров распакуйте тестовые данные (из директории `compgraph`):

    (shad_env)$ cd compgraph
    (shad_env)$ tar -xzf resources/extract_me.tgz -C resources

Примеры запуска скриптов:

    # посмотреть доступные опции конкретного скрипта
    (shad_env)$ python compgraph/examples/run_word_count.py --help
    
    # Word Count на корпусе текстов
    (shad_env)$ python compgraph/examples/run_word_count.py \
        -i compgraph/resources/text_corpus.txt \
        -o word_count.jsonl
    
    # TF-IDF (инвертированный индекс)
    (shad_env)$ python compgraph/examples/run_inverted_index.py \
        -i compgraph/resources/text_corpus.txt \
        -o tfidf.jsonl \
        --doc-column doc_id \
        --text-column text \
        --result-column tf_idf
    
    # Средняя скорость движения по городу
    (shad_env)$ python compgraph/examples/run_yandex_maps.py \
        -t compgraph/resources/travel_times.txt \
        -l compgraph/resources/road_graph_data.txt \
        -o yandex_speed.jsonl

