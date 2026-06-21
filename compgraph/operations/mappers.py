import datetime
import zoneinfo

from .operations_base import TRowsGenerator, Mapper, TRow
import string
import typing as tp
import re
import math


class DummyMapper(Mapper):
    """Yield exactly the row passed"""

    def __call__(self, row: TRow) -> TRowsGenerator:
        yield row


class FilterPunctuation(Mapper):
    """Left only non-punctuation symbols"""

    def __init__(self, column: str):
        """
        :param column: name of column to process
        """
        self._column = column

    def __call__(self, row: TRow) -> TRowsGenerator:
        row[self._column] = "".join(token for token in row[self._column] if token not in string.punctuation)
        yield row


class LowerCase(Mapper):
    """Replace column value with value in lower case"""

    def __init__(self, column: str):
        """
        :param column: name of column to process
        """
        self._column = column

    def __call__(self, row: TRow) -> TRowsGenerator:
        row[self._column] = row[self._column].lower()
        yield row


class Split(Mapper):
    """Split row on multiple rows by separator"""

    def __init__(self, column: str, separator: str | None = None) -> None:
        """
        :param column: name of column to split
        :param separator: string to separate by
        """
        self._column = column
        self._separator = separator

    @staticmethod
    def _word_generator(row, separator):
        start = 0
        for pattern in re.finditer(separator, row):
            yield row[start:pattern.start()]
            start = pattern.end()
        yield row[start:]

    def __call__(self, row: TRow) -> TRowsGenerator:
        for word in self._word_generator(row[self._column], self._separator or "\\s+"):
            to_yield = row.copy()
            to_yield[self._column] = word
            yield to_yield


class Product(Mapper):
    """Calculates product of multiple columns"""

    def __init__(self, columns: tp.Sequence[str], result_column: str = 'product') -> None:
        """
        :param columns: column names to product
        :param result_column: column name to save product in
        """
        self._columns = columns
        self._result_column = result_column

    def __call__(self, row: TRow) -> TRowsGenerator:
        row[self._result_column] = math.prod(
            row[column] for column in self._columns
        )
        yield row


class Filter(Mapper):
    """Remove records that don't satisfy some condition"""

    def __init__(self, condition: tp.Callable[[TRow], bool]) -> None:
        """
        :param condition: if condition is not true - remove record
        """
        self._condition = condition

    def __call__(self, row: TRow) -> TRowsGenerator:
        if self._condition(row):
            yield row


class Project(Mapper):
    """Leave only mentioned columns"""

    def __init__(self, columns: tp.Sequence[str]) -> None:
        """
        :param columns: names of columns
        """
        self._columns = columns

    def __call__(self, row: TRow) -> TRowsGenerator:
        yield {k: v for k, v in row.items() if k in self._columns}


class Division(Mapper):
    """Calculate division of two columns"""

    def __init__(self, column_first: str, column_second: str, result: str) -> None:
        self._first = column_first
        self._second = column_second
        self._result = result

    def __call__(self, row: TRow) -> TRowsGenerator:
        row[self._result] = row[self._first] / row[self._second]
        yield row


class Logarithm(Mapper):
    """Calculate logarithm with base"""

    def __init__(self, column: str, base: tp.Optional[float] = None) -> None:
        self._column = column
        self._base = [base] if base is not None else []

    def __call__(self, row: TRow) -> TRowsGenerator:
        row[self._column] = math.log(row[self._column], *self._base)
        yield row


class ToNegative(Mapper):
    """Add unary minus"""

    def __init__(self, column: str) -> None:
        self._column = column

    def __call__(self, row: TRow) -> TRowsGenerator:
        row[self._column] = -row[self._column]
        yield row


class Rename(Mapper):
    """Rename column"""

    def __init__(self, old_name: str, new_name: str) -> None:
        self._old_name = old_name
        self._new_name = new_name

    def __call__(self, row: TRow) -> TRowsGenerator:
        row[self._new_name] = row[self._old_name]
        del row[self._old_name]
        yield row


class Haversine(Mapper):
    """Calculate haversine distance between two points"""

    EARTH_RADIUS = 6373

    def __init__(self, column_start: str, column_end: str, column_result: str) -> None:
        self._column_start = column_start
        self._column_end = column_end
        self._column_result = column_result

    def __call__(self, row: TRow) -> TRowsGenerator:
        row[self._column_result] = Haversine.haversine_distance(*row[self._column_start], *row[self._column_end])
        yield row

    @staticmethod
    def haversine_distance(lon_start, lat_start, lon_end, lat_end) -> float:
        (
            lat_start, lat_end,
            lon_start, lon_end
        ) = [
            math.radians(arr) for arr in
            [lat_start, lat_end, lon_start, lon_end]
        ]

        diff_lon = lon_start - lon_end
        diff_lat = lat_start - lat_end

        x = math.sin(diff_lat / 2) ** 2 + (
                math.cos(lat_start) * math.cos(lat_end) * math.sin(diff_lon / 2) ** 2
        )
        return 2 * Haversine.EARTH_RADIUS * math.asin(math.sqrt(x))


class FromTimestampToDatetime(Mapper):
    """Converts timestamp to datetime"""

    def __init__(
            self,
            column: str,
            timezone: str | None = None,
            year_column: str | None = None,
            month_column: str | None = None,
            weekday_column: str | None = None,
            hour_column: str | None = None,
            minute_column: str | None = None,
            second_column: str | None = None
    ) -> None:
        self.column = column
        self.kwargs = {}
        self.timezone = zoneinfo.ZoneInfo(timezone if timezone is not None else 'UTC')
        for symbol, date_column in zip(
                'YmaHMS',
                [
                    year_column, month_column, weekday_column,
                    hour_column, minute_column, second_column
                ]
        ):
            if date_column is not None:
                self.kwargs[date_column] = symbol

    def __call__(self, row: TRow) -> TRowsGenerator:
        date = datetime.datetime.fromisoformat(row[self.column] + '+00:00').astimezone(self.timezone)
        yield_row = row.copy()
        for date_column, symbol in self.kwargs.items():
            x: str | int = date.strftime(f'%{symbol}')
            if symbol != 'a':
                x = int(x)
            yield_row[date_column] = x
        yield yield_row


class TimestampDiff(Mapper):
    """Score timestamp difference between two timestamps."""

    def __init__(self, column_end: str, column_start: str, result: str) -> None:
        self._column_end = column_end
        self._column_start = column_start
        self._result = result

    def __call__(self, row: TRow) -> TRowsGenerator:
        yield_row = row.copy()
        yield_row[self._result] = (
                datetime.datetime.fromisoformat(row[self._column_end]) -
                datetime.datetime.fromisoformat(row[self._column_start])
        ).total_seconds()
        yield yield_row


class ToHours(Mapper):
    """Convert seconds to hours"""

    def __init__(self, column: str) -> None:
        self._column = column

    def __call__(self, row: TRow) -> TRowsGenerator:
        row[self._column] = row[self._column] / 3600
        yield row
