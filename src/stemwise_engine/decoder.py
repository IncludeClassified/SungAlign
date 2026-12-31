"""Standalone adapter around the PC engine's CTC forward recursion.

This is not an acoustic model: the caller supplies ordered token IDs and frame
log probabilities from their own singing recognizer. Rows are normalized before decoding. Every result is estimated.
"""
from __future__ import annotations
import math
import numpy as np
from .acoustic_inputs import CURRENT_BUDGET
from .ctc_numerics import forward_path


def align_tokens(log_probs, targets, *, frame_ms: float, blank: int = 0, origin_ms: float = 0):
    """Force-align the full ordered target, returning a separate interval per occurrence."""
    p = np.asarray(log_probs, dtype=np.float64)
    if p.ndim != 2 or not 1 <= p.shape[0] <= 100_000 or not 2 <= p.shape[1] <= 4096:
        raise ValueError("invalid emission shape")
    if not np.isfinite(p).all() or np.any(p > 1e-7):
        raise ValueError("emissions must be finite, nonpositive log weights")
    if (type(frame_ms) not in (int,float) or type(origin_ms) not in (int,float)
            or not math.isfinite(frame_ms) or frame_ms <= 0 or not math.isfinite(origin_ms)
            or origin_ms < 0 or origin_ms + p.shape[0]*frame_ms > 7_200_000):
        raise ValueError("invalid frame clock")
    values = list(targets)
    if type(blank) is not int or not 0 <= blank < p.shape[1] or not values or len(values) > 4096:
        raise ValueError("invalid blank or targets")
    if any(type(x) is not int or x == blank or not 0 <= x < p.shape[1] for x in values):
        raise ValueError("target token outside vocabulary or blank")
    if p.shape[0] < len(values) + sum(a == b for a, b in zip(values, values[1:])):
        raise ValueError("not enough emission frames for complete target")
    # Normalize supplied log weights to actual per-frame probabilities before scoring.
    p = p - p.max(axis=1, keepdims=True)
    p = p - np.logaddexp.reduce(p, axis=1, keepdims=True)
    expanded = np.full(2*len(values)+1, blank, dtype=np.int32)
    expanded[1::2] = values
    frames, states = p.shape[0], len(expanded)
    if frames * states > 5_000_000:
        raise ValueError("alignment exceeds the standalone 5-million-state limit; use shorter windows")
    CURRENT_BUDGET.require(frames=frames, states=states, arrays=5, retained_bytes=p.nbytes)
    emissions = p[:, expanded]
    skip = (expanded[2:] != blank) & (expanded[2:] != expanded[:-2])
    # The upstream forward component gives the total probability of all complete paths.
    _, partition = forward_path(emissions, skip)
    if not math.isfinite(partition):
        raise ValueError("no complete target path")
    score = np.full(states, -np.inf)
    score[:2] = emissions[0, :2]
    predecessor = np.zeros((frames, states), dtype=np.int8)
    for t in range(1, frames):
        step = np.r_[[-np.inf], score[:-1]]
        leap = np.r_[[-np.inf, -np.inf], np.where(skip, score[:-2], -np.inf)]
        choices = np.stack((score, step, leap))
        predecessor[t] = choices.argmax(axis=0)
        score = choices.max(axis=0) + emissions[t]
    state = states - (2 if score[-2] >= score[-1] else 1)
    best_score = float(score[state])
    if not math.isfinite(best_score):
        raise ValueError("no complete decoded path")
    path = np.zeros(frames, dtype=np.int32)
    for t in range(frames-1, -1, -1):
        path[t] = state
        if t:
            state -= int(predecessor[t,state])
    output = []
    for index, token in enumerate(values):
        occupied = np.flatnonzero(path == 2*index+1)
        if not occupied.size:
            raise ValueError("decoded target missing")
        output.append({"occurrence":index, "tokenId":token, "startMs":origin_ms+int(occupied[0])*frame_ms,
                       "endMs":origin_ms+(int(occupied[-1])+1)*frame_ms, "status":"estimated"})
    return {"tokens":output, "completePathLogProbability":partition, "bestPathLogProbability":best_score}
