"""Import before numpy: one OpenBLAS thread a process. It reserves about 32 MB for each core (640 MB on 20 cores), and when
the machine has none left it ends the process with exit code 1 and no traceback, its pool's workers left behind."""
import os

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
