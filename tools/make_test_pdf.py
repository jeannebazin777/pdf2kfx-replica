#!/usr/bin/env python3
"""Genere un PDF de test N pages, sans dependance, xref correct.
Chaque page: fond gris clair + gros numero + cadre, pour verifier le rendu.
Usage: python3 make_test_pdf.py out.pdf [npages] [W] [H]
"""
import sys, zlib

def pdf(path, npages=2, W=420, H=595):
    objs = []  # list of bytes (object bodies, without "N 0 obj")
    def add(body): objs.append(body); return len(objs)  # returns obj number

    # 1 catalog, 2 pages tree — reserve numbers
    catalog_n = 1
    pages_n = 2
    font_n = 3
    objs.append(None); objs.append(None); objs.append(None)  # placeholders 1..3

    kids = []
    for i in range(1, npages+1):
        # content stream
        txt = ("q 0.9 0.9 0.9 rg 0 0 %d %d re f Q\n"      # light gray bg
               "2 w 0.2 0.2 0.2 RG 20 20 %d %d re S\n"     # dark frame
               "BT /F1 120 Tf 1 0 0 1 %d %d Tm (%d) Tj ET\n"  # big page number
               "BT /F1 20 Tf 1 0 0 1 40 %d Tm (page %d / %d) Tj ET\n"
               % (W, H, W-40, H-40, W//2-40, H//2-40, i, 40, i, npages))
        stream = txt.encode("latin-1")
        content_n = add(b"<< /Length %d >>\nstream\n%s\nendstream" % (len(stream), stream))
        page_n = add(b"<< /Type /Page /Parent %d 0 R /MediaBox [0 0 %d %d] "
                     b"/Resources << /Font << /F1 %d 0 R >> >> /Contents %d 0 R >>"
                     % (pages_n, W, H, font_n, content_n))
        kids.append(page_n)

    objs[catalog_n-1] = b"<< /Type /Catalog /Pages %d 0 R >>" % pages_n
    objs[pages_n-1] = (b"<< /Type /Pages /Kids [%s] /Count %d >>"
                       % (b" ".join(b"%d 0 R" % k for k in kids), npages))
    objs[font_n-1] = b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"

    out = bytearray(b"%PDF-1.6\n%\xe2\xe3\xcf\xd3\n")
    offsets = [0]*(len(objs)+1)
    for n in range(1, len(objs)+1):
        offsets[n] = len(out)
        out += b"%d 0 obj\n" % n + objs[n-1] + b"\nendobj\n"
    xref_pos = len(out)
    out += b"xref\n0 %d\n" % (len(objs)+1)
    out += b"0000000000 65535 f \n"
    for n in range(1, len(objs)+1):
        out += b"%010d 00000 n \n" % offsets[n]
    out += (b"trailer\n<< /Size %d /Root %d 0 R >>\nstartxref\n%d\n%%%%EOF\n"
            % (len(objs)+1, catalog_n, xref_pos))
    with open(path, "wb") as f:
        f.write(out)
    print("wrote", path, len(out), "bytes,", npages, "pages", W, "x", H)

if __name__ == "__main__":
    path = sys.argv[1]
    n = int(sys.argv[2]) if len(sys.argv) > 2 else 2
    W = int(sys.argv[3]) if len(sys.argv) > 3 else 420
    H = int(sys.argv[4]) if len(sys.argv) > 4 else 595
    pdf(path, n, W, H)
