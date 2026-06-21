import json

import click

from compgraph.algorithms import yandex_maps_graph


@click.command()
@click.option(
    "-t",
    "--time-input-path",
    required=True,
    help="Input JSONL file with timing data (one JSON object per line).",
)
@click.option(
    "-l",
    "--length-input-path",
    required=True,
    help="Input JSONL file with length/geometry data (one JSON object per line).",
)
@click.option(
    "-o",
    "--output-path",
    default="-",
    help="Output file in JSONL format. '-' means stdout.",
    show_default=True,
)
@click.option(
    "--enter-time-column",
    default="enter_time",
    help="Name of the column with edge enter timestamp.",
    show_default=True,
)
@click.option(
    "--leave-time-column",
    default="leave_time",
    help="Name of the column with edge leave timestamp.",
    show_default=True,
)
@click.option(
    "--edge-id-column",
    default="edge_id",
    help="Name of the edge id column.",
    show_default=True,
)
@click.option(
    "--start-coord-column",
    default="start",
    help="Name of the column with start coordinate.",
    show_default=True,
)
@click.option(
    "--end-coord-column",
    default="end",
    help="Name of the column with end coordinate.",
    show_default=True,
)
@click.option(
    "--weekday-result-column",
    default="weekday",
    help="Name of the result column for weekday.",
    show_default=True,
)
@click.option(
    "--hour-result-column",
    default="hour",
    help="Name of the result column for hour of day.",
    show_default=True,
)
@click.option(
    "--speed-result-column",
    default="speed",
    help="Name of the result column for speed.",
    show_default=True,
)
@click.option(
    "--timezone",
    default="UTC",
    help="Timezone name used to interpret enter/leave timestamps.",
    show_default=True,
)
def main(
        time_input_path: str,
        length_input_path: str,
        output_path: str,
        enter_time_column: str,
        leave_time_column: str,
        edge_id_column: str,
        start_coord_column: str,
        end_coord_column: str,
        weekday_result_column: str,
        hour_result_column: str,
        speed_result_column: str,
        timezone: str,
) -> None:
    graph = yandex_maps_graph(
        input_stream_name_time="time",
        input_stream_name_length="length",
        enter_time_column=enter_time_column,
        leave_time_column=leave_time_column,
        edge_id_column=edge_id_column,
        start_coord_column=start_coord_column,
        end_coord_column=end_coord_column,
        weekday_result_column=weekday_result_column,
        hour_result_column=hour_result_column,
        speed_result_column=speed_result_column,
        timezone=timezone,
    )

    output_filepath = output_path

    result = graph.run(time=lambda: map(json.loads, open(time_input_path)),
                       length=lambda: map(json.loads, open(length_input_path)))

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
