import click
import json

from compgraph.algorithms import word_count_graph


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
    "--text-column",
    default="text",
    help="Name of the input text column.",
    show_default=True,
)
@click.option(
    "--count-column",
    default="count",
    help="Name of the output count column.",
    show_default=True,
)
def main(input_path: str, output_path: str, text_column: str, count_column: str) -> None:
    graph = word_count_graph(input_stream_name="input", text_column=text_column, count_column=count_column)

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
