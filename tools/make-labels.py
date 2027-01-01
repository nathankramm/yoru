#!/usr/bin/env python3
"""Print yoru.py's STOCK table: what Omarchy says each taught key does.

    lua tools/stock-binds.lua stock force > /tmp/binds
    python3 tools/make-labels.py /tmp/binds

Paste the output over STOCK in yoru.py after checking the tips against a new
release, not before: the table records what the tips were written against.
"""
import importlib.util
import os
import sys

here = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("yoru", os.path.join(here, "..", "yoru.py"))
yoru = importlib.util.module_from_spec(spec)
spec.loader.exec_module(yoru)

binds = {}
with open(sys.argv[1]) as fh:
    for line in fh:
        kind, keys, desc = line.rstrip("\n").split("\t")[:3]
        norm = yoru._own_key(keys)
        if kind == "BIND" and norm:
            binds[norm] = desc
taught = {k for t in yoru.KNOWLEDGE for k in yoru.taught_keys(t, binds)}
print("STOCK = {")
for mods, key in sorted(taught & set(binds), key=lambda k: (sorted(k[0]), k[1])):
    print("    %r: %r," % ("+".join(sorted(mods) + [key]), binds[(mods, key)]))
print("}")
