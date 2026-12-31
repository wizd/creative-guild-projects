"""gz.py <in> <out>: reproducible gzip for embedded web assets."""
import gzip
import sys

with open(sys.argv[1], "rb") as i, open(sys.argv[2], "wb") as o:
    o.write(gzip.compress(i.read(), 9, mtime=0))
