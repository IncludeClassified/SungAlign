"""Model-independent resource and clock helpers from StemWise PC acoustic_inputs.py."""
from dataclasses import dataclass

CTC_MINIMUM_SAMPLES = 400


def resampled_sample_count(frames: int, source_rate: int, target_rate: int) -> int:
    if any(type(value) is not int or value <= 0 for value in (frames, source_rate, target_rate)):
        raise ValueError('acoustic sample-count metadata is invalid')
    return (frames * target_rate + source_rate - 1) // source_rate


def chunk_ranges(sample_count: int, chunk_samples: int, *, minimum_samples: int = CTC_MINIMUM_SAMPLES) -> tuple[tuple[int, int], ...]:
    if (type(sample_count) is not int or type(chunk_samples) is not int
            or type(minimum_samples) is not int or minimum_samples <= 0
            or sample_count < minimum_samples or chunk_samples < minimum_samples):
        raise ValueError('audio is shorter than the model receptive minimum or chunk size is invalid')
    chunks = []
    start = 0
    while start < sample_count:
        stop = min(start + chunk_samples, sample_count)
        if 0 < sample_count-stop < minimum_samples:
            stop = sample_count
        chunks.append((start, stop))
        start = stop
    return tuple(chunks)


@dataclass(frozen=True)
class AcousticBudget:
    available_bytes: int | None = None

    def require(self, *, frames: int = 0, states: int = 0, arrays: int = 1, item_bytes: int = 8,
                retained_bytes: int = 0) -> None:
        values = (frames, states, arrays, item_bytes, retained_bytes)
        if any(type(value) is not int or value < 0 for value in values):
            raise ValueError('acoustic budget dimensions are invalid')
        required = frames*states*arrays*item_bytes+retained_bytes
        if not required:
            return
        from stemwise_engine.analysis_resources import available_memory_bytes
        available = available_memory_bytes() if self.available_bytes is None else self.available_bytes
        if type(available) is not int or available < 0:
            raise ValueError('Available acoustic memory is invalid')
        if required > available:
            raise AcousticBudgetExceeded('acoustic-memory-capacity-unavailable')

    def require_recording(self, retained_bytes: int) -> None:
        self.require(retained_bytes=retained_bytes)


class AcousticBudgetExceeded(ValueError):
    """The operation cannot allocate safely with the currently available capacity."""


CURRENT_BUDGET = AcousticBudget()


