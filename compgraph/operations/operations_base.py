from abc import abstractmethod, ABC
import typing as tp
from itertools import groupby

TRow = dict[str, tp.Any]
TRowsIterable = tp.Iterable[TRow]
TRowsGenerator = tp.Generator[TRow, None, None]


class Operation(ABC):
    @abstractmethod
    def __call__(self, rows: TRowsIterable, *args: tp.Any, **kwargs: tp.Any) -> TRowsGenerator:
        pass


class Read(Operation):
    def __init__(self, filename: str, parser: tp.Callable[[str], TRow]) -> None:
        self._filename = filename
        self._parser = parser

    def __call__(self, *args: tp.Any, **kwargs: tp.Any) -> TRowsGenerator:
        with open(self._filename) as f:
            for line in f:
                yield self._parser(line)


class ReadIterFactory(Operation):
    def __init__(self, name: str) -> None:
        self._name = name

    def __call__(self, *args: tp.Any, **kwargs: tp.Any) -> TRowsGenerator:
        for row in kwargs[self._name]():
            yield row


# Operations


class Mapper(ABC):
    """Base class for mappers"""

    @abstractmethod
    def __call__(self, row: TRow) -> TRowsGenerator:
        """
        :param row: one table row
        """
        pass


class Map(Operation):
    def __init__(self, mapper: Mapper) -> None:
        self._mapper = mapper

    def __call__(self, rows: TRowsIterable, *args: tp.Any, **kwargs: tp.Any) -> TRowsGenerator:
        for row in rows:
            yield from self._mapper(row)


class Reducer(ABC):
    """Base class for reducers"""

    @abstractmethod
    def __call__(self, group_key: tuple[str, ...], rows: TRowsIterable) -> TRowsGenerator:
        """
        :param rows: table rows
        """
        pass


class Reduce(Operation):
    def __init__(self, reducer: Reducer, keys: tp.Sequence[str]) -> None:
        self._reducer = reducer
        self._keys = keys

    def __call__(self, rows: TRowsIterable, *args: tp.Any, **kwargs: tp.Any) -> TRowsGenerator:
        for _, group in groupby(rows, key=lambda row: tuple(row[column] for column in self._keys)):
            yield from self._reducer(tuple(self._keys), group)


class Joiner(ABC):
    """Base class for joiners"""

    def __init__(self, suffix_a: str = '_1', suffix_b: str = '_2') -> None:
        self._a_suffix = suffix_a
        self._b_suffix = suffix_b

    @abstractmethod
    def __call__(self, keys: tp.Sequence[str], rows_a: TRowsIterable, rows_b: TRowsIterable) -> TRowsGenerator:
        """
        :param keys: join keys
        :param rows_a: left table rows
        :param rows_b: right table rows
        """
        pass


class Join(Operation):
    def __init__(self, joiner: Joiner, keys: tp.Sequence[str]):
        self._keys = keys
        self._joiner = joiner

    def _groupby(self, rows: TRowsIterable):
        return groupby(rows, lambda row: tuple(row[column] for column in self._keys))

    @staticmethod
    def _next(it):
        return next(it, (None, None))

    def __call__(self, rows: TRowsIterable, *args: tp.Any, **kwargs: tp.Any) -> TRowsGenerator:
        assert len(args) > 0
        assert hasattr(args[0], '__iter__')
        left_rows = rows
        right_rows = args[0]

        left_iter = self._groupby(left_rows)
        right_iter = self._groupby(right_rows)

        left_key, left_group = self._next(left_iter)
        right_key, right_group = self._next(right_iter)

        while (left_key is not None) and (right_key is not None) and (left_group is not None) and (
                right_group is not None):
            if left_key < right_key:
                yield from self._joiner(self._keys, left_group, [])
                left_key, left_group = self._next(left_iter)
            elif right_key < left_key:
                yield from self._joiner(self._keys, [], right_group)
                right_key, right_group = self._next(right_iter)
            else:
                yield from self._joiner(self._keys, left_group, right_group)
                left_key, left_group = self._next(left_iter)
                right_key, right_group = self._next(right_iter)

        while left_key is not None and left_group is not None:
            yield from self._joiner(self._keys, left_group, [])
            left_key, left_group = self._next(left_iter)
        while right_key is not None and right_group is not None:
            yield from self._joiner(self._keys, [], right_group)
            right_key, right_group = self._next(right_iter)
