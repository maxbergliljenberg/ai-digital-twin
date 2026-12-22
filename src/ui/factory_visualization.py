from html import escape

import plotly.graph_objects as go


NODE_STYLES = {

    "supplier": ("#A78BFA", "square", "Supplier"),

    "storage": ("#94A3B8", "square", "Storage"),

    "input_storage": ("#EF4444", "circle", "Input buffer"),

    "output_storage": ("#3B82F6", "square", "Output buffer"),

    "production": ("#CBD5E1", "diamond", "Production"),

    "assembly": ("#22C55E", "diamond", "Assembly"),

    "truck": ("#F59E0B", "triangle-up", "Forklift"),

    "customer": ("#14B8A6", "square", "Customer")
}


EDGE_COLORS = {

    "input": "#EF4444",

    "output": "#3B82F6",

    "transport": "#F59E0B",

    "external": "#94A3B8"
}


def build_factory_graph(config):

    nodes = []

    edges = []

    input_locations = {

        connection["location_id"]

        for line in config["production_lines"]

        for connection in line["inputs"]
    }

    output_locations = {

        connection["location_id"]

        for line in config["production_lines"]

        for connection in line["outputs"]
    }

    for location_id, location in config["locations"].items():

        if (
            location_id in input_locations
            and location_id not in output_locations
        ):

            kind = "input_storage"

        elif (
            location_id in output_locations
            and location_id not in input_locations
        ):

            kind = "output_storage"

        else:

            kind = "storage"

        capacity = location["capacity_units"]

        nodes.append({

            "node_id": f"location:{location_id}",

            "label": location_id,

            "zone": location["zone"],

            "kind": kind,

            "details": [

                f"Location: {location_id}",

                f"Material: {location['material_id']}",

                f"Initial stock: {location['initial_units']}",

                f"Capacity: {capacity if capacity is not None else 'Unlimited'}"
            ]
        })

    for line in config["production_lines"]:

        line_id = line["line_id"]

        node_id = f"line:{line_id}"

        nodes.append({

            "node_id": node_id,

            "label": line_id,

            "zone": line["zone"],

            "kind": (

                "assembly"

                if line["role"] == "assembly"

                else "production"
            ),

            "details": [

                line.get("name", line_id),

                f"Cycle time: {line['cycle_time_seconds']} seconds",

                f"Input locations: {len(line['inputs'])}",

                f"Output locations: {len(line['outputs'])}"
            ]
        })

        for connection in line["inputs"]:

            edges.append({

                "source": (
                    f"location:{connection['location_id']}"
                ),

                "target": node_id,

                "edge_type": "input",

                "label": (
                    f"Consumption: "
                    f"{connection['units_per_cycle']} units per cycle"
                )
            })

        for connection in line["outputs"]:

            edges.append({

                "source": node_id,

                "target": (
                    f"location:{connection['location_id']}"
                ),

                "edge_type": "output",

                "label": (
                    f"Production: "
                    f"{connection['units_per_cycle']} units per cycle"
                )
            })

    for truck in config["trucks"]:

        nodes.append({

            "node_id": f"truck:{truck['truck_id']}",

            "label": truck["truck_id"],

            "zone": truck["home_zone"],

            "kind": "truck",

            "details": [

                f"Forklift: {truck['truck_id']}",

                f"Home zone: {truck['home_zone']}",

                f"Capacity: {truck['capacity_racks']} racks",

                "Service zones: "
                + ", ".join(
                    truck["allowed_service_zones"]
                )
            ]
        })

    for route in config["transport_routes"]:

        edges.append({

            "source": f"location:{route['source']}",

            "target": f"location:{route['destination']}",

            "edge_type": "transport",

            "label": (

                f"{route['route_id']} — "

                f"{route['type']} — "

                f"{route['loaded_travel_minutes']} loaded minutes"
            )
        })

    for supplier in config.get("suppliers", []):

        supplier_id = supplier["supplier_id"]

        node_id = f"supplier:{supplier_id}"

        destination = config["locations"][
            supplier["destination"]
        ]

        nodes.append({

            "node_id": node_id,

            "label": supplier_id,

            "zone": destination["zone"],

            "kind": "supplier",

            "details": [

                f"Supplier: {supplier_id}",

                f"Delivery quantity: {supplier['delivery_quantity']}",

                f"Interval: {supplier['delivery_interval_minutes']} minutes"
            ]
        })

        edges.append({

            "source": node_id,

            "target": (
                f"location:{supplier['destination']}"
            ),

            "edge_type": "external",

            "label": "Supplier delivery"
        })

    for customer in config.get("customers", []):

        customer_id = customer["customer_id"]

        node_id = f"customer:{customer_id}"

        source = config["locations"][
            customer["source"]
        ]

        nodes.append({

            "node_id": node_id,

            "label": customer_id,

            "zone": source["zone"],

            "kind": "customer",

            "details": [

                f"Customer: {customer_id}",

                f"Order quantity: {customer['order_quantity']}",

                f"Order interval: {customer['order_interval_minutes']} minutes"
            ]
        })

        edges.append({

            "source": f"location:{customer['source']}",

            "target": node_id,

            "edge_type": "external",

            "label": "Customer delivery"
        })

    return {
        "nodes": nodes,
        "edges": edges
    }


def filter_factory_graph(graph, zone=None):

    if zone is None:

        return graph

    local_nodes = {

        node["node_id"]

        for node in graph["nodes"]

        if node["zone"] == zone
    }

    edges = [

        edge for edge in graph["edges"]

        if edge["source"] in local_nodes

        or edge["target"] in local_nodes
    ]

    visible_nodes = set(local_nodes)

    for edge in edges:

        visible_nodes.add(edge["source"])

        visible_nodes.add(edge["target"])

    nodes = [

        node for node in graph["nodes"]

        if node["node_id"] in visible_nodes
    ]

    return {
        "nodes": nodes,
        "edges": edges
    }


def layout_factory_graph(graph, zones):

    columns = {

        "supplier": 0,

        "storage": 1,

        "input_storage": 1,

        "production": 2,

        "assembly": 2,

        "output_storage": 3,

        "truck": 4,

        "customer": 4
    }

    positions = {}

    panels = []

    top = 0

    for zone in zones:

        zone_nodes = [

            node for node in graph["nodes"]

            if node["zone"] == zone
        ]

        if not zone_nodes:

            continue

        groups = {
            index: []
            for index in range(5)
        }

        for node in zone_nodes:

            column = columns[node["kind"]]

            groups[column].append(node)

        max_count = max(
            len(group)
            for group in groups.values()
        )

        height = 1.7 + max_count * 1.2

        bottom = top - height

        for column, group in groups.items():

            for row, node in enumerate(group):

                positions[node["node_id"]] = (

                    column * 2.8,

                    top - 0.9 - row * 1.2
                )

        panels.append({

            "zone": zone,

            "top": top,

            "bottom": bottom
        })

        top = bottom - 0.45

    return positions, panels


def create_factory_figure(config, zone=None):

    graph = filter_factory_graph(
        build_factory_graph(config),
        zone
    )

    positions, panels = layout_factory_graph(
        graph,
        config["zones"]
    )

    figure = go.Figure()

    for panel in panels:

        figure.add_shape(

            type="rect",

            x0=-1.4,

            x1=12.6,

            y0=panel["bottom"],

            y1=panel["top"],

            fillcolor="rgba(100,116,139,0.08)",

            line={
                "color": "rgba(148,163,184,0.4)",
                "width": 1
            },

            layer="below"
        )

        figure.add_annotation(

            x=-1.2,

            y=panel["top"] - 0.1,

            text=escape(panel["zone"]),

            showarrow=False,

            xanchor="left",

            yanchor="top",

            font={
                "size": 13,
                "color": "#CBD5E1"
            }
        )

    for edge in graph["edges"]:

        source_x, source_y = positions[edge["source"]]

        target_x, target_y = positions[edge["target"]]

        figure.add_annotation(

            x=target_x,

            y=target_y,

            ax=source_x,

            ay=source_y,

            xref="x",

            yref="y",

            axref="x",

            ayref="y",

            text="",

            showarrow=True,

            arrowhead=2,

            arrowwidth=1.5,

            arrowcolor=EDGE_COLORS[
                edge["edge_type"]
            ],

            standoff=12
        )

    if graph["edges"]:

        edge_x = []

        edge_y = []

        edge_labels = []

        edge_colors = []

        for edge in graph["edges"]:

            sx, sy = positions[edge["source"]]

            tx, ty = positions[edge["target"]]

            edge_x.append((sx + tx) / 2)

            edge_y.append((sy + ty) / 2)

            edge_labels.append(
                escape(edge["label"])
            )

            edge_colors.append(
                EDGE_COLORS[edge["edge_type"]]
            )

        figure.add_trace(

            go.Scatter(

                x=edge_x,

                y=edge_y,

                mode="markers",

                marker={
                    "size": 6,
                    "color": edge_colors
                },

                text=edge_labels,

                hovertemplate="%{text}<extra></extra>",

                showlegend=False
            )
        )

    for kind, style in NODE_STYLES.items():

        nodes = [

            node for node in graph["nodes"]

            if node["kind"] == kind
        ]

        if not nodes:

            continue

        color, symbol, label = style

        figure.add_trace(

            go.Scatter(

                x=[
                    positions[node["node_id"]][0]
                    for node in nodes
                ],

                y=[
                    positions[node["node_id"]][1]
                    for node in nodes
                ],

                mode="markers+text",

                marker={
                    "size": 19,
                    "color": color,
                    "symbol": symbol
                },

                text=[
                    escape(node["label"])
                    for node in nodes
                ],

                textposition="bottom center",

                textfont={"size": 10},

                hovertext=[

                    "<br>".join(
                        escape(str(detail))
                        for detail in node["details"]
                    )

                    for node in nodes
                ],

                hovertemplate="%{hovertext}<extra></extra>",

                name=label
            )
        )

    height = 500

    y_range = [-5, 1]

    if panels:

        height = max(
            500,
            min(
                1800,
                int(
                    abs(panels[-1]["bottom"]) * 60
                )
            )
        )

        y_range = [
            panels[-1]["bottom"] - 0.3,
            0.3
        ]

    figure.update_layout(

        template="plotly_dark",

        height=height,

        paper_bgcolor="rgba(0,0,0,0)",

        plot_bgcolor="rgba(0,0,0,0)",

        margin={
            "l": 10,
            "r": 10,
            "t": 35,
            "b": 10
        },

        xaxis={
            "visible": False,
            "range": [-1.6, 12.8]
        },

        yaxis={
            "visible": False,
            "range": y_range
        },

        legend={
            "orientation": "h"
        },

        dragmode="pan"
    )

    return figure