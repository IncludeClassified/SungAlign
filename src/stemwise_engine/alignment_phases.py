"""Order-constrained candidate selection extracted from StemWise PC alignment_phases.py."""
from typing import Any

def ordered_endpoint_candidate_path(
    options: list[list[tuple[dict[str, Any], str | None]]],
) -> list[tuple[dict[str, Any], str | None]] | None:
    """Prefer publisher priority among complete non-overlapping candidate paths."""
    states: list[tuple[tuple[int, ...], list[tuple[dict[str, Any], str | None]]]] = [((), [])]
    for choices in options:
        next_states = []
        for priority, (timing, publisher) in enumerate(choices):
            compatible = [state for state in states
                          if not state[1] or state[1][-1][0]["endMs"] <= timing["startMs"]]
            if compatible:
                rank, path = min(compatible, key=lambda state: state[0])
                next_states.append((rank + ((priority,) if publisher is not None else ()),
                                    path + [(timing, publisher)]))
        if not next_states:
            return None
        states = next_states
    return min(states, key=lambda state: state[0])[1]


