from .operations_base import TRowsIterable, TRowsGenerator, Reducer, TRow
import heapq
from collections import defaultdict


class FirstReducer(Reducer):
    """Yield only first row from passed ones"""

    def __call__(self, group_key: tuple[str, ...], rows: TRowsIterable) -> TRowsGenerator:
        for row in rows:
            yield row
            break


class TopN(Reducer):
    """Calculate top N by value"""

    def __init__(self, column: str, n: int) -> None:
        """
        :param column: column name to get top by
        :param n: number of top values to extract
        """
        self._column_max = column
        self._n = n

    def __call__(self, group_key: tuple[str, ...], rows: TRowsIterable) -> TRowsGenerator:
        heap: list[tuple[float, int, TRow]] = []
        for idx, row in enumerate(rows):
            value = row[self._column_max]
            item = (value, idx, row)
            if len(heap) < self._n:
                heapq.heappush(heap, item)
            elif value > heap[0][0]:
                heapq.heapreplace(heap, item)

        for _, _, row in heap:
            yield row


class TermFrequency(Reducer):
    """Calculate frequency of values in column"""

    def __init__(self, words_column: str, result_column: str = 'tf') -> None:
        """
        :param words_column: name for column with words
        :param result_column: name for result column
        """
        self._words_column = words_column
        self._result_column = result_column

    def __call__(self, group_key: tuple[str, ...], rows: TRowsIterable) -> TRowsGenerator:
        count_words = defaultdict(int)
        row_iterator = iter(rows)
        first_row = next(row_iterator)
        count_words[first_row[self._words_column]] += 1
        template = {key: first_row[key] for key in group_key}
        for row in row_iterator:
            count_words[row[self._words_column]] += 1
        total = sum(count_words.values())

        for key, value in count_words.items():
            template_copy = template.copy()
            template_copy[self._result_column] = value / total
            template_copy[self._words_column] = key
            yield template_copy


class Count(Reducer):
    """
    Count records by key
    Example for group_key=('a',) and column='d'
        {'a': 1, 'b': 5, 'c': 2}
        {'a': 1, 'b': 6, 'c': 1}
        =>
        {'a': 1, 'd': 2}
    """

    def __init__(self, column: str) -> None:
        """
        :param column: name for result column
        """
        self._column = column

    def __call__(self, group_key: tuple[str, ...], rows: TRowsIterable) -> TRowsGenerator:
        counter = 0
        rows_iterator = iter(rows)
        counter += 1
        first_row = next(rows_iterator)
        template = {k: first_row[k] for k in group_key}
        for row in rows_iterator:
            counter += 1
        template[self._column] = counter
        yield template


class Sum(Reducer):
    """
    Sum values aggregated by key
    Example for key=('a',) and column='b'
        {'a': 1, 'b': 2, 'c': 4}
        {'a': 1, 'b': 3, 'c': 5}
        =>
        {'a': 1, 'b': 5}
    """

    def __init__(self, column: str) -> None:
        """
        :param column: name for sum column
        """
        self._column = column

    def __call__(self, group_key: tuple[str, ...], rows: TRowsIterable) -> TRowsGenerator:
        count_sum = 0
        rows_iterator = iter(rows)
        first_row = next(rows_iterator)
        count_sum += first_row[self._column]
        template = {k: first_row[k] for k in group_key}
        for row in rows_iterator:
            count_sum += row[self._column]
        template[self._column] = count_sum
        yield template
