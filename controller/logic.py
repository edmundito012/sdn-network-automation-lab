"""Pure functions used by the Ryu applications and offline checks."""
from collections import deque


def shortest_path(graph, src, dst):
    """Return a deterministic shortest directed path, or None."""
    queue = deque([[src]])
    visited = {src}
    while queue:
        path = queue.popleft()
        if path[-1] == dst:
            return path
        for neighbor in sorted(graph.get(path[-1], {})):
            if neighbor not in visited:
                visited.add(neighbor)
                queue.append(path + [neighbor])
    return None


def allowed(src, dst):
    """Original lab's directed policy for distinct host IDs 1–10."""
    if not (1 <= src <= 10 and 1 <= dst <= 10):
        return False
    restrictions = {1: {7, 8}, 2: {3}, 4: {5, 7}}
    if src in restrictions:
        return dst in restrictions[src]
    return not (src == 6 and dst == 5)
