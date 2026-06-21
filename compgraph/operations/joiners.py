from .operations_base import TRowsIterable, TRowsGenerator, Joiner
import typing as tp


class InnerJoiner(Joiner):
    """Join with inner strategy"""

    def _join(self, keys, row_a, row_b):
        join_result = {}
        for suffix, row in zip((self._a_suffix, self._b_suffix), (row_a, row_b)):
            for key, value in row.items():
                if key in keys or not (key in row_a and key in row_b):
                    join_result[key] = value
                else:
                    join_result[key + suffix] = value
        return join_result

    def __call__(self, keys: tp.Sequence[str], rows_a: TRowsIterable, rows_b: TRowsIterable) -> TRowsGenerator:
        rows_b = list(rows_b)
        for row_a in rows_a:
            for row_b in rows_b:
                yield self._join(keys, row_a, row_b)


class OuterJoiner(InnerJoiner):
    """Join with outer strategy"""

    def __call__(self, keys: tp.Sequence[str], rows_a: TRowsIterable, rows_b: TRowsIterable) -> TRowsGenerator:
        yield from super().__call__(keys, rows_a or [{}, ], list(rows_b) or [{}, ])


class LeftJoiner(InnerJoiner):
    """Join with left strategy"""

    def __call__(self, keys: tp.Sequence[str], rows_a: TRowsIterable, rows_b: TRowsIterable) -> TRowsGenerator:
        yield from super().__call__(keys, rows_a, rows_b or [{}, ])


class RightJoiner(LeftJoiner):
    """Join with right strategy"""

    def __call__(self, keys: tp.Sequence[str], rows_a: TRowsIterable, rows_b: TRowsIterable) -> TRowsGenerator:
        yield from super().__call__(keys, rows_b, rows_a)
