import typing as tp

from . import operations as ops


class Graph:
    """Computational graph implementation"""

    def __init__(self) -> None:
        self.operation: ops.Operation | None = None
        self.previous_graphs: tp.List['Graph'] = []

    @staticmethod
    def _graph_init_with_args(operation: ops.Operation, previous_graphs: tp.List['Graph']) -> 'Graph':
        """Construct new graph and initialize private fields"""

        graph = Graph()
        graph.operation = operation
        graph.previous_graphs = previous_graphs
        return graph

    @staticmethod
    def graph_from_iter(name: str) -> 'Graph':
        """Construct new graph which reads data from row iterator (in form of sequence of Rows
        from 'kwargs' passed to 'run' method) into graph data-flow
        Use ops.ReadIterFactory
        :param name: name of kwarg to use as data source
        """
        return Graph._graph_init_with_args(ops.ReadIterFactory(name), [])

    @staticmethod
    def graph_from_file(filename: str, parser: tp.Callable[[str], ops.TRow]) -> 'Graph':
        """Construct new graph extended with operation for reading rows from file
        Use ops.Read
        :param filename: filename to read from
        :param parser: parser from string to Row
        """
        return Graph._graph_init_with_args(ops.Read(filename, parser), [])

    def _add_operation(self, operation: ops.Operation) -> 'Graph':
        """Construct new graph extended with operation"""
        return Graph._graph_init_with_args(operation, [self])

    def map(self, mapper: ops.Mapper) -> 'Graph':
        """Construct new graph extended with map operation with particular mapper
        :param mapper: mapper to use
        """
        return self._add_operation(ops.Map(mapper))

    def reduce(self, reducer: ops.Reducer, keys: tp.Sequence[str]) -> 'Graph':
        """Construct new graph extended with reduce operation with particular reducer
        :param reducer: reducer to use
        :param keys: keys for grouping
        """
        return self._add_operation(ops.Reduce(reducer, keys))

    def sort(self, keys: tp.Sequence[str]) -> 'Graph':
        """Construct new graph extended with sort operation
        :param keys: sorting keys (typical is tuple of strings)
        """
        return self._add_operation(ops.Sort(keys))

    def join(self, joiner: ops.Joiner, join_graph: 'Graph', keys: tp.Sequence[str]) -> 'Graph':
        """Construct new graph extended with join operation with another graph
        :param joiner: join strategy to use
        :param join_graph: other graph to join with
        :param keys: keys for grouping
        """
        return Graph._graph_init_with_args(ops.Join(joiner, keys), [self, join_graph])

    def run(self, **kwargs: tp.Any) -> ops.TRowsIterable:
        """Single method to start execution; data sources passed as kwargs"""
        if self.operation is None:
            raise ValueError("operation must be specified")
        if not self.previous_graphs:
            yield from self.operation(**kwargs)
        else:
            yield from self.operation(*[
                prev_graphs.run(**kwargs) for prev_graphs in self.previous_graphs
            ])
