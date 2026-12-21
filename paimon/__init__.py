import os

# NumPy's math library reserves about 600 MB for threads that are not needed here.
# This must be set before NumPy is imported.
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
