#!/usr/bin/env python3
"""pdf2kfx.py — PDF -> KFX Print Replica (stylet plein ecran sur Kindle Scribe).

Pipeline : PDF --[kpf_generator_replica]--> KPF --[KFX Output plugin]--> KFX.

Usage (doit tourner sous l'interpreteur de calibre pour PIL + le plugin) :
    calibre-debug pdf2kfx.py -- input.pdf output.kfx [--title "Titre"]

Le KFX resultant a les features yj_textbook + yj_pdf_support + yj_fixed_layout
(PAS yj_non_pdf_fixed_layout) et embarque le PDF brut : le fond s'affiche et
le stylet ecrit plein ecran sur le Scribe.
"""
import sys, os, argparse, subprocess, tempfile, shutil

KCW = os.environ.get("KCW_DIR", "/Users/kabonix/kcw")
CALIBRE_DEBUG = os.environ.get(
    "CALIBRE_DEBUG", "/Applications/calibre.app/Contents/MacOS/calibre-debug")
KFXLIB_DIR = os.environ.get(
    "KFXLIB_DIR", "/Users/kabonix/Downloads/calibre-kfx-output-1.56.0")


def log(*a):
    print("[pdf2kfx]", *a, file=sys.stderr)


def generate_kpf(pdf_path, kpf_path, title):
    for _p in (os.path.dirname(os.path.abspath(__file__)), KCW):
        if _p not in sys.path:
            sys.path.insert(0, _p)
    import kpf_generator_replica as G
    G.generate_kpf_from_pdf(pdf_path, kpf_path, title=title)


def convert_kpf_to_kfx(kpf_path, kfx_path):
    """Run the KFX Output plugin on the KPF. It writes <kpf>.kfx next to it."""
    produced = os.path.splitext(kpf_path)[0] + ".kfx"
    if os.path.exists(produced):
        os.unlink(produced)
    # -d = personal document (PDOC) -> enables the Scribe stylus layer.
    subprocess.run([CALIBRE_DEBUG, "-r", "KFX Output", "--", "-d", kpf_path],
                   check=True)
    if not os.path.exists(produced):
        raise SystemExit("KFX Output produced no file next to %s" % kpf_path)
    shutil.move(produced, kfx_path)


def validate(kfx_path):
    if KFXLIB_DIR not in sys.path:
        sys.path.insert(0, KFXLIB_DIR)
    try:
        from kfxlib import YJ_Book
        b = YJ_Book(kfx_path)
        b.decode_book()
        ok = True
        try:
            b.check_consistency()
            consistency = "OK"
        except Exception as e:
            consistency = repr(e)
            ok = False
        log("VALIDATION: is_print_replica=%s has_pdf_resource=%s check_consistency=%s"
            % (b.is_print_replica, b.has_pdf_resource, consistency))
        if not (b.is_print_replica and b.has_pdf_resource and ok):
            log("WARNING: le KFX ne satisfait pas tous les invariants replica")
        return b.is_print_replica and b.has_pdf_resource and ok
    except Exception as e:
        log("VALIDATION indisponible:", repr(e))
        return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pdf")
    ap.add_argument("kfx")
    ap.add_argument("--title", default=None)
    ap.add_argument("--keep-kpf", action="store_true",
                    help="conserver le .kpf intermediaire a cote du .kfx")
    argv = sys.argv[1:]
    if "--" in argv:
        argv = argv[argv.index("--") + 1:]
    args = ap.parse_args(argv)

    title = args.title or os.path.splitext(os.path.basename(args.pdf))[0]
    pdf_path = os.path.abspath(args.pdf)
    kfx_path = os.path.abspath(args.kfx)

    if args.keep_kpf:
        kpf_path = os.path.splitext(kfx_path)[0] + ".kpf"
    else:
        kpf_path = tempfile.mktemp(suffix=".kpf")

    try:
        log("1/3 PDF -> KPF :", pdf_path)
        generate_kpf(pdf_path, kpf_path, title)
        log("      KPF:", kpf_path, os.path.getsize(kpf_path), "octets")

        log("2/3 KPF -> KFX (KFX Output)")
        convert_kpf_to_kfx(kpf_path, kfx_path)
        log("      KFX:", kfx_path, os.path.getsize(kfx_path), "octets")

        log("3/3 validation")
        validate(kfx_path)
        log("TERMINE ->", kfx_path)
    finally:
        if not args.keep_kpf and os.path.exists(kpf_path):
            os.unlink(kpf_path)


if __name__ == "__main__":
    main()
