"""Linux memory admission from StemWise PC analysis_resources.py."""
from pathlib import Path

def available_memory_bytes():
    # The PC engine runs on Linux; include its cgroup limit when one is present.
    fields = dict(line.split(':', 1) for line in Path('/proc/meminfo').read_text(encoding='ascii').splitlines())
    available = int(fields['MemAvailable'].split()[0]) * 1024
    limit = Path('/sys/fs/cgroup/memory.max')
    if limit.exists():
        maximum = limit.read_text(encoding='ascii').strip()
        if maximum != 'max':
            used = int(limit.with_name('memory.current').read_text(encoding='ascii'))
            available = min(available, max(0, int(maximum)-used))
    return available


