from pathlib import Path

import pytest

from src.simulation.factory_engine import (
    load_factory_config
)

from src.ui.factory_visualization import (
    build_factory_graph,
    filter_factory_graph,
    layout_factory_graph,
    create_factory_figure
)


@pytest.fixture
def factory_config():

    root = Path(__file__).resolve().parents[1]

    return load_factory_config(
        root / "config" / "factory.yaml"
    )


def test_factory_graph_nodes(factory_config):

    graph = build_factory_graph(factory_config)

    assert len(graph["nodes"]) == 27

    assert len(graph["edges"]) == 23


def test_production_connections(factory_config):

    graph = build_factory_graph(factory_config)

    assert any(

        edge["source"] == "location:LINE_01_INPUT_A"

        and edge["target"] == "line:LINE_01"

        and edge["edge_type"] == "input"

        for edge in graph["edges"]
    )


def test_transport_connection(factory_config):

    graph = build_factory_graph(factory_config)

    assert any(

        edge["source"] == "location:LINE_01_OUTPUT"

        and edge["target"] == "location:ASSEMBLY_HOODS"

        and edge["edge_type"] == "transport"

        for edge in graph["edges"]
    )


def test_truck_home_zone(factory_config):

    graph = build_factory_graph(factory_config)

    truck = next(

        node for node in graph["nodes"]

        if node["node_id"] == "truck:TRUCK_01"
    )

    assert truck["zone"] == "AREA_01"


def test_zone_filter(factory_config):

    graph = build_factory_graph(factory_config)

    filtered = filter_factory_graph(
        graph,
        "AREA_01"
    )

    node_ids = {
        node["node_id"]
        for node in filtered["nodes"]
    }

    assert "line:LINE_01" in node_ids

    assert "line:LINE_02" not in node_ids

    assert "location:WAREHOUSE_A" in node_ids

    assert "location:ASSEMBLY_HOODS" in node_ids


def test_graph_updates_for_new_truck(factory_config):

    truck = factory_config["trucks"][0].copy()

    truck["truck_id"] = "TRUCK_04"

    factory_config["trucks"].append(truck)

    graph = build_factory_graph(factory_config)

    assert len(graph["nodes"]) == 28

    assert any(

        node["node_id"] == "truck:TRUCK_04"

        for node in graph["nodes"]
    )


def test_factory_layout(factory_config):

    graph = build_factory_graph(factory_config)

    positions, panels = layout_factory_graph(
        graph,
        factory_config["zones"]
    )

    assert len(positions) == len(graph["nodes"])

    assert len(set(positions.values())) == len(
        positions
    )

    assert len(panels) == 5


def test_create_factory_figure(factory_config):

    figure = create_factory_figure(
        factory_config
    )

    assert len(figure.data) > 0

    assert len(figure.layout.annotations) > 0