import click
import json

from compgraph.algorithms import inverted_index_graph


@click.command()
@click.option(
    "-i",
    "--input-path",
    help="Input JSONL file (one JSON object per line).",
    required=True,
)
@click.option(
    "-o",
    "--output-path",
    default="-",
    help="Output file in JSONL format. '-' means stdout.",
    show_default=True,
)
@click.option(
    "--doc-column",
    default="doc_id",
    help="Name of the input doc column.",
    show_default=True,
)
@click.option(
    "--text-column",
    default="text",
    help="Name of the input text column.",
    show_default=True,
)
@click.option(
    "--result-column",
    default="tf_idf",
    help="Name of the result column.",
    show_default=True,
)
def main(input_path: str, output_path: str, doc_column: str, text_column: str, result_column: str) -> None:
    graph = inverted_index_graph(input_stream_name="input", doc_column=doc_column, text_column=text_column,
                                 result_column=result_column)

    input_filepath = input_path
    output_filepath = output_path

    result = graph.run(input=lambda: map(json.loads, open(input_filepath)))

    if output_path == '-':
        for line in result:
            print(line)
    else:
        # pyrefly: ignore  # no-matching-overload
        with open(output_filepath, "w") as out:
            for row in result:
                print(row, file=out)


if __name__ == "__main__":
    main()
