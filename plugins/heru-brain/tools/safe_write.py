#!/usr/bin/env python3
"""Create-only writer for shared files. Usage: safe_write.py <path> < content   (or --text "...").
Writes the file only if it does not exist; otherwise writes <name>-<UTC stamp><ext> next to it and prints which. Never overwrites."""
import sys, os, datetime
p = sys.argv[1]
data = sys.argv[3] if len(sys.argv) > 3 and sys.argv[2] == "--text" else sys.stdin.read()
os.makedirs(os.path.dirname(os.path.abspath(p)), exist_ok=True)
if os.path.exists(p):
    b, e = os.path.splitext(p); p = b + "-" + datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%d-%H%M%S") + e
with open(p, "x") as f:
    f.write(data)
print("written", p)
