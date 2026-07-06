#!/usr/bin/env python3
"""pdf2kfx_gui.py — standalone PDF -> KFX Print Replica converter (no calibre GUI).

Run with calibre's interpreter (it bundles PyQt6, podofo, PIL, kfxlib):
    /Applications/calibre.app/Contents/MacOS/calibre-debug pdf2kfx_gui.py

Pick PDFs, convert, and get a .kfx per PDF (written next to it by default).
Sideload the .kfx to the Kindle Scribe (USB -> documents/). It is a real
Print Replica: the page renders and the stylus writes full screen.
"""
import os, sys, tempfile, shutil, subprocess

_HERE = os.path.dirname(os.path.abspath(__file__))
KCW = os.environ.get("KCW_DIR", "/Users/kabonix/kcw")
CALIBRE_DEBUG = os.environ.get(
    "CALIBRE_DEBUG", "/Applications/calibre.app/Contents/MacOS/calibre-debug")
for _p in (_HERE, KCW):           # find kpf_generator_replica.py next to us first
    if _p not in sys.path:
        sys.path.insert(0, _p)

# generator runs in-process (fast, uses calibre's podofo/PIL). The KPF->KFX
# step MUST use the installed KFX Output plugin (kfxlib 2.15) via calibre-debug
# -r; the standalone kfxlib 1.56 fails to build the position maps for these
# print-replica KPFs.
import kpf_generator_replica as G

from qt.core import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QListWidget,
    QProgressBar, QLabel, QFileDialog, QThread, pyqtSignal, Qt, QCheckBox)


def convert_pdf(pdf_path, kfx_path, title):
    tmp = tempfile.mkdtemp(prefix=".pdf2kfx-")
    try:
        kpf_path = os.path.join(tmp, "book.kpf")
        G.generate_kpf_from_pdf(pdf_path, kpf_path, title=title)
        # KPF -> KFX via the installed KFX Output plugin (writes <base>.kfx)
        # -d = personal document (PDOC) -> enables the Scribe stylus layer.
        proc = subprocess.run(
            [CALIBRE_DEBUG, "-r", "KFX Output", "--", "-d", kpf_path, kfx_path],
            capture_output=True, text=True)
        if not os.path.exists(kfx_path):
            tail = "\n".join((proc.stdout + proc.stderr).strip().splitlines()[-6:])
            raise RuntimeError("KFX Output failed:\n" + tail)
        return os.path.getsize(kfx_path)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


class Worker(QThread):
    # emitted from the worker thread; only signals cross back to the GUI
    progress = pyqtSignal(int, int, str)      # done, total, current name
    one_done = pyqtSignal(str, bool, str)     # pdf, ok, message
    all_done = pyqtSignal(int, int)           # ok_count, total

    def __init__(self, pdfs, out_dir):
        super().__init__()
        self.pdfs = pdfs
        self.out_dir = out_dir

    def run(self):
        ok = 0
        n = len(self.pdfs)
        for i, pdf in enumerate(self.pdfs):
            name = os.path.basename(pdf)
            self.progress.emit(i, n, name)
            try:
                title = os.path.splitext(name)[0]
                out_dir = self.out_dir or os.path.dirname(pdf)
                kfx = os.path.join(out_dir, os.path.splitext(name)[0] + ".kfx")
                size = convert_pdf(pdf, kfx, title)
                ok += 1
                self.one_done.emit(pdf, True, "%s  (%.1f MB)" % (kfx, size / 1e6))
            except Exception:
                self.one_done.emit(pdf, False,
                                   traceback.format_exc().strip().splitlines()[-1])
        self.progress.emit(n, n, "")
        self.all_done.emit(ok, n)


class MainWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("PDF → KFX Replica (Kindle Scribe)")
        self.resize(640, 460)
        self.out_dir = None
        self.worker = None

        v = QVBoxLayout(self)
        self.list = QListWidget()
        v.addWidget(QLabel("PDFs to convert:"))
        v.addWidget(self.list, 1)

        row = QHBoxLayout()
        add = QPushButton("Add PDFs…"); add.clicked.connect(self.add_pdfs)
        rm = QPushButton("Remove"); rm.clicked.connect(self.remove_sel)
        clr = QPushButton("Clear"); clr.clicked.connect(self.list.clear)
        row.addWidget(add); row.addWidget(rm); row.addWidget(clr); row.addStretch(1)
        v.addLayout(row)

        row2 = QHBoxLayout()
        self.same_dir = QCheckBox("Save next to each PDF"); self.same_dir.setChecked(True)
        self.same_dir.stateChanged.connect(self.toggle_outdir)
        self.out_btn = QPushButton("Output folder…"); self.out_btn.setEnabled(False)
        self.out_btn.clicked.connect(self.pick_outdir)
        self.out_lbl = QLabel("")
        row2.addWidget(self.same_dir); row2.addWidget(self.out_btn)
        row2.addWidget(self.out_lbl, 1)
        v.addLayout(row2)

        self.bar = QProgressBar(); self.bar.setValue(0)
        v.addWidget(self.bar)
        self.status = QLabel("Ready.")
        v.addWidget(self.status)

        self.convert = QPushButton("Convert to KFX Replica")
        self.convert.clicked.connect(self.start)
        v.addWidget(self.convert)

    def add_pdfs(self):
        files, _ = QFileDialog.getOpenFileNames(
            self, "Choose PDF files", os.path.expanduser("~"), "PDF files (*.pdf)")
        have = {self.list.item(i).text() for i in range(self.list.count())}
        for f in files:
            if f not in have:
                self.list.addItem(f)

    def remove_sel(self):
        for it in self.list.selectedItems():
            self.list.takeItem(self.list.row(it))

    def toggle_outdir(self):
        self.out_btn.setEnabled(not self.same_dir.isChecked())
        if self.same_dir.isChecked():
            self.out_dir = None
            self.out_lbl.setText("")

    def pick_outdir(self):
        d = QFileDialog.getExistingDirectory(self, "Output folder")
        if d:
            self.out_dir = d
            self.out_lbl.setText(d)

    def start(self):
        pdfs = [self.list.item(i).text() for i in range(self.list.count())]
        if not pdfs:
            self.status.setText("Add some PDFs first.")
            return
        self.convert.setEnabled(False)
        self.bar.setMaximum(len(pdfs)); self.bar.setValue(0)
        self.results = []
        self.worker = Worker(pdfs, None if self.same_dir.isChecked() else self.out_dir)
        self.worker.progress.connect(self.on_progress)
        self.worker.one_done.connect(self.on_one)
        self.worker.all_done.connect(self.on_all)
        self.worker.start()

    def on_progress(self, done, total, name):
        self.bar.setValue(done)
        if name:
            self.status.setText("Converting %d/%d: %s" % (done + 1, total, name))

    def on_one(self, pdf, ok, msg):
        self.results.append((pdf, ok, msg))

    def on_all(self, ok, total):
        self.convert.setEnabled(True)
        fails = [m for _, o, m in self.results if not o]
        txt = "Done: %d/%d converted." % (ok, total)
        if fails:
            txt += "  Failures: " + " | ".join(fails[:5])
        self.status.setText(txt)


def main():
    app = QApplication.instance() or QApplication(sys.argv)
    w = MainWindow()
    w.show()
    app.exec()


if __name__ == "__main__":
    main()
