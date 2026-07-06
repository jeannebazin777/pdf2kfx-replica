#!/usr/bin/env python3
"""Dump RAW KDF fragments (pre-conversion) from a KPF, via KpfContainer.
Shows exactly what Kindle Create authored, before the KFX Output plugin
regenerates position maps / navigation.
Usage: calibre-debug dump_kdf_raw.py -- file.kpf [type ...]
"""
import sys, os
KFXLIB = "/Users/kabonix/Downloads/calibre-kfx-output-1.56.0"
if KFXLIB not in sys.path:
    sys.path.insert(0, KFXLIB)
from kfxlib import YJ_Book
from kfxlib.kpf_container import KpfContainer
from kfxlib.ion_text import IonText
from kfxlib.ion import IonBLOB

argv = sys.argv[1:]
if "--" in argv:
    argv = argv[argv.index("--") + 1:]
path = argv[0]
want = set(argv[1:]) if len(argv) > 1 else None

b = YJ_Book(path)
b.symtab.creating_yj_local_symbols = True
c = KpfContainer(b.symtab, b.get_datafile_from_file(path) if hasattr(b, "get_datafile_from_file") else None, book=b)
# Simpler: use book's own container discovery
b2 = YJ_Book(path)
from kfxlib.yj_container import YJFragmentList
b2.locate_book_datafiles()
frags = YJFragmentList()
for df in b2.container_datafiles:
    cont = KpfContainer(b2.symtab, df, book=b2)
    cont.deserialize()
    frags.extend(cont.get_fragments())

import collections
counts = collections.Counter(f.ftype for f in frags)
print("RAW fragment types:", dict(counts))

def ser(v):
    if isinstance(v, IonBLOB):
        return "<BLOB %d>" % len(v)
    return IonText(None).serialize_single_value(v)

seen = collections.Counter()
for f in frags:
    if want and f.ftype not in want:
        continue
    if seen[f.ftype] >= 2:   # first 2 of each type
        continue
    seen[f.ftype] += 1
    print("\n#### %s fid=%r ####" % (f.ftype, f.fid))
    print(ser(f.value))
