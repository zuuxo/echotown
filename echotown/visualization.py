from __future__ import annotations

import matplotlib.pyplot as plt
import networkx as nx

from .city import City



def plot_city(city: City, infected: set[int] | None = None, title: str = "EchoTown") -> None:
    infected = infected or set()
    graph = city.graph
    pos = nx.spring_layout(graph, seed=42)

    node_sizes = [80 + city.agents[n].influence * 140 for n in graph.nodes]
    node_colors = [1 if n in infected else 0 for n in graph.nodes]

    plt.figure(figsize=(12, 9))
    nx.draw_networkx_edges(graph, pos, alpha=0.15)
    nx.draw_networkx_nodes(
        graph,
        pos,
        node_size=node_sizes,
        node_color=node_colors,
        alpha=0.85,
        cmap=plt.cm.coolwarm,
    )
    plt.title(title)
    plt.axis("off")
    plt.tight_layout()
    plt.show()
