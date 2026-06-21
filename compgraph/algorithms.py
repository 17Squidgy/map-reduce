from . import Graph, operations


def word_count_graph(input_stream_name: str, text_column: str = 'text', count_column: str = 'count') -> Graph:
    """Constructs graph which counts words in text_column of all rows passed"""
    return Graph.graph_from_iter(input_stream_name) \
        .map(operations.FilterPunctuation(text_column)) \
        .map(operations.LowerCase(text_column)) \
        .map(operations.Split(text_column)) \
        .sort([text_column]) \
        .reduce(operations.Count(count_column), [text_column]) \
        .sort([count_column, text_column])


def inverted_index_graph(input_stream_name: str, doc_column: str = 'doc_id', text_column: str = 'text',
                         result_column: str = 'tf_idf') -> Graph:
    """Constructs graph which calculates td-idf for every word/document pair"""
    first_graph = Graph.graph_from_iter(input_stream_name) \
        .map(operations.FilterPunctuation(text_column)) \
        .map(operations.LowerCase(text_column)) \
        .map(operations.Split(text_column))

    count_docs = Graph.graph_from_iter(input_stream_name).reduce(operations.Count('count'), tuple())

    tf = first_graph.sort([doc_column]) \
        .reduce(operations.TermFrequency(text_column, 'tf'), [doc_column]) \
        .sort([text_column])

    idf = tf.reduce(operations.Count('count'), (text_column,)) \
        .join(
        operations.InnerJoiner(suffix_a='_word', suffix_b='_doc'),
        count_docs,
        tuple()
    ) \
        .map(operations.Division('count_doc', 'count_word', 'idf')) \
        .map(operations.Logarithm('idf')) \
        .map(operations.Project(['idf', text_column]))

    return tf.join(operations.InnerJoiner(), idf, (text_column,)) \
        .map(operations.Product(['idf', 'tf'], result_column)) \
        .map(operations.Project([doc_column, text_column, result_column])) \
        .reduce(operations.TopN(result_column, 3), (text_column,)) \
        .sort([doc_column, text_column])


def pmi_graph(input_stream_name: str, doc_column: str = 'doc_id', text_column: str = 'text',
              result_column: str = 'pmi') -> Graph:
    """Constructs graph which gives for every document the top 10 words ranked by pointwise mutual information"""
    split_words_and_filter = Graph.graph_from_iter(input_stream_name) \
        .map(operations.FilterPunctuation(text_column)) \
        .map(operations.LowerCase(text_column)) \
        .map(operations.Split(text_column)) \
        .map(operations.Filter(lambda row: len(row[text_column]) > 4)) \
        .sort([doc_column, text_column]) \
        .reduce(operations.Count('doc_count'), [doc_column, text_column]) \
        .map(operations.Filter(lambda row: row['doc_count'] >= 2))

    total_docs = split_words_and_filter.reduce(operations.Sum('doc_count'), [doc_column])

    tf = split_words_and_filter.join(operations.InnerJoiner('','_overall'), total_docs, [doc_column]) \
        .map(operations.Division('doc_count', 'doc_count_overall', 'tf')) \
        .map(operations.Project([doc_column, text_column, 'tf'])) \
        .sort([text_column])

    count_words = split_words_and_filter.reduce(operations.Sum('doc_count'), tuple())

    idf = split_words_and_filter.sort([text_column]) \
        .reduce(operations.Sum('doc_count'), [text_column]) \
        .map(operations.Rename('doc_count', 'count_for_word')) \
        .join(operations.InnerJoiner(), count_words, tuple()) \
        .map(operations.Division('count_for_word', 'doc_count', 'idf')) \
        .map(operations.Project([text_column, 'idf']))

    return tf.join(operations.InnerJoiner(), idf, [text_column]) \
        .map(operations.Division('tf', 'idf', result_column)) \
        .map(operations.Logarithm(result_column)) \
        .map(operations.Project([doc_column, text_column, result_column])) \
        .sort([doc_column]) \
        .reduce(operations.TopN(result_column, 10), [doc_column]) \
        .map(operations.ToNegative(result_column)) \
        .sort([doc_column, result_column]) \
        .map(operations.ToNegative(result_column))


def yandex_maps_graph(input_stream_name_time: str, input_stream_name_length: str,
                      enter_time_column: str = 'enter_time', leave_time_column: str = 'leave_time',
                      edge_id_column: str = 'edge_id', start_coord_column: str = 'start', end_coord_column: str = 'end',
                      weekday_result_column: str = 'weekday', hour_result_column: str = 'hour',
                      speed_result_column: str = 'speed', timezone: str = 'UTC') -> Graph:
    """Constructs graph which measures average speed in km/h depending on the weekday and hour"""
    edge_info = Graph.graph_from_iter(input_stream_name_length) \
        .map(operations.Haversine(start_coord_column, end_coord_column, 'distance')) \
        .map(operations.Project([edge_id_column, 'distance'])) \
        .sort([edge_id_column])

    time_graph = Graph.graph_from_iter(input_stream_name_time) \
        .map(
        operations.FromTimestampToDatetime(enter_time_column, timezone=timezone, weekday_column=weekday_result_column,
                                           hour_column=hour_result_column)) \
        .map(operations.TimestampDiff(leave_time_column, enter_time_column, 'total_time')) \
        .map(operations.ToHours('total_time')) \
        .sort([edge_id_column]) \
        .join(operations.InnerJoiner(), edge_info, [edge_id_column]) \
        .sort([weekday_result_column, hour_result_column])

    total_time = time_graph.reduce(operations.Sum('total_time'), [weekday_result_column, hour_result_column])
    total_distance = time_graph.reduce(operations.Sum('distance'), [weekday_result_column, hour_result_column])

    return total_time.join(operations.InnerJoiner(), total_distance, [weekday_result_column, hour_result_column]) \
        .map(operations.Division('distance', 'total_time', speed_result_column)) \
        .map(operations.Project([weekday_result_column, hour_result_column, speed_result_column]))
