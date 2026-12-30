"""Which step of the build changed which bytes (insert.stage, read by tools/writes.py)."""
import blas  # noqa: F401  before numpy
import numpy as np


class Journal:
    def __init__(self):
        self.files, self.state, self.writes = {}, {}, []  # writes: (writer, file, start, end, old, new)

    def watch(self, name, data):
        """Follow `data`, a bytearray the build changes in place."""
        self.files[name], self.state[name] = data, bytes(data)

    def step(self, writer):
        """Record what changed since the last step as `writer`'s."""
        for name, data in self.files.items():
            old, new = self.state[name], bytes(data)
            if old == new:
                continue
            common = min(len(old), len(new))
            changed = np.flatnonzero(np.frombuffer(old, np.uint8, common) != np.frombuffer(new, np.uint8, common))
            if len(changed):
                for run in np.split(changed, np.flatnonzero(np.diff(changed) != 1) + 1):
                    start, end = int(run[0]), int(run[-1]) + 1
                    self.writes.append((writer, name, start, end, old[start:end], new[start:end]))
            if len(new) != len(old):
                self.writes.append((writer, name, common, max(len(old), len(new)), old[common:], new[common:]))
            self.state[name] = new
