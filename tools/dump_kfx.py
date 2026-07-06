#!/usr/bin/env python3
"""dump_kfx.py — disseque un KPF/KFX via kfxlib (oracle AVR1 ou notre sortie).
Usage: python3 dump_kfx.py fichier.kpf [--full] [--type $164]
"""
import sys, os, collections

KFXLIB_DIR = os.environ.get("KFXLIB_DIR",
    "/Users/kabonix/Downloads/calibre-kfx-output-1.56.0")
if KFXLIB_DIR not in sys.path:
    sys.path.insert(0, KFXLIB_DIR)

from kfxlib import YJ_Book
from kfxlib.ion_text import IonText
from kfxlib.ion import IonBLOB

def ser(value, maxlen=4000):
    try:
        s = IonText(None).serialize_single_value(value)
    except Exception as e:
        return "<serialize err: %r>" % e
    if len(s) > maxlen:
        return s[:maxlen] + "\n   ...[%d chars total]" % len(s)
    return s

def main():
    path = sys.argv[1]
    full = "--full" in sys.argv
    only_type = None
    if "--type" in sys.argv:
        only_type = sys.argv[sys.argv.index("--type")+1]

    b = YJ_Book(path)
    b.decode_book()
    print("=== %s ===" % path)
    print("is_print_replica:", b.is_print_replica)
    print("has_pdf_resource:", b.has_pdf_resource)
    try:
        b.check_consistency()
        print("check_consistency: OK")
    except Exception as e:
        print("check_consistency:", repr(e))

    counts = collections.Counter()
    for f in b.fragments:
        counts[f.ftype] += 1
    print("\n=== fragment types (%d total) ===" % len(b.fragments))
    for t, c in sorted(counts.items()):
        print("  %-8s x%d" % (t, c))

    if only_type:
        print("\n=== dump %s ===" % only_type)
        for f in b.fragments:
            if f.ftype == only_type:
                print("--- fid=%r ---" % (f.fid,))
                if isinstance(f.value, IonBLOB):
                    print("  <BLOB %d bytes> head=%r" % (len(f.value), bytes(f.value)[:16]))
                else:
                    print(" ", ser(f.value))
        return

    if full:
        print("\n=== ALL fragments ===")
        for f in b.fragments:
            print("\n#### %s  fid=%r ####" % (f.ftype, f.fid))
            if isinstance(f.value, IonBLOB):
                print("  <BLOB %d bytes> head=%r" % (len(f.value), bytes(f.value)[:16]))
            else:
                print(" ", ser(f.value, maxlen=20000 if full else 4000))

if __name__ == "__main__":
    main()
