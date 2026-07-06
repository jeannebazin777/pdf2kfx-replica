#!/usr/bin/env python
"""GUI action: convert selected PDF books to KFX Print Replica (Kindle Scribe).

Kept intentionally minimal and SYNCHRONOUS for maximum stability. Everything
runs on the GUI thread; the only heavy step is a blocking subprocess.run() of a
self-contained runner in a SEPARATE calibre-debug process. No background
threads, no ThreadedJob, no calibre imports off the main thread, no dropdown
menu — all of those triggered off-main-thread Qt/NSWindow crashes on this
calibre/macOS combo. The UI briefly freezes while converting; that is expected.
"""
import os, sys, shutil, tempfile, subprocess, traceback

from calibre.gui2.actions import InterfaceAction
from calibre.gui2 import error_dialog, info_dialog
from calibre.customize.ui import find_plugin


def _find_calibre_debug():
    exe = "calibre-debug.exe" if os.name == "nt" else "calibre-debug"
    cand = os.path.join(os.path.dirname(sys.executable), exe)
    if os.path.exists(cand):
        return cand
    found = shutil.which(exe)
    if found:
        return found
    for base in ("/Applications/calibre.app/Contents/MacOS", "/usr/bin", "/usr/local/bin"):
        p = os.path.join(base, exe)
        if os.path.exists(p):
            return p
    return exe


class PDFReplicaAction(InterfaceAction):
    name = "PDF to Replica KFX"
    action_spec = ("PDF → KFX Replica", None,
                   "Convert the selected PDF books to stylus-writable KFX Print Replica",
                   "Ctrl+Shift+R")
    action_type = "current"

    def genesis(self):
        try:
            icon = get_icons("images/icon.png", "PDF to Replica KFX")  # noqa: F821
            self.qaction.setIcon(icon)
        except Exception:
            pass
        self.qaction.triggered.connect(self.run_convert)
        self._workdir = None

    def _ensure_runner(self):
        if self._workdir and os.path.exists(os.path.join(self._workdir, "pdf2kfx_runner.py")):
            return os.path.join(self._workdir, "pdf2kfx_runner.py")
        self._workdir = tempfile.mkdtemp(prefix="pdfreplica-plugin-")
        for name in ("pdf2kfx_runner.py", "kpf_generator_replica.py"):
            data = get_resources(name)  # noqa: F821  (injected by calibre)
            if isinstance(data, str):
                data = data.encode("utf-8")
            with open(os.path.join(self._workdir, name), "wb") as f:
                f.write(data)
        return os.path.join(self._workdir, "pdf2kfx_runner.py")

    def run_convert(self):
        if find_plugin("KFX Output") is None:
            return error_dialog(self.gui, "KFX Output required",
                "This plugin needs the “KFX Output” plugin (by jhowell). Install it "
                "from Preferences → Plugins → Get new plugins, then try again.", show=True)

        rows = self.gui.library_view.selectionModel().selectedRows()
        if not rows:
            return error_dialog(self.gui, "No selection",
                                "Select one or more PDF books first.", show=True)

        try:
            runner = self._ensure_runner()
        except Exception as e:
            return error_dialog(self.gui, "Setup failed",
                                "Could not prepare the converter: %r" % e, show=True)

        calibre_debug = _find_calibre_debug()
        book_ids = list(self.gui.library_view.get_selected_ids())
        db = self.gui.current_db.new_api

        from qt.core import QApplication, Qt
        ok, fails = 0, []
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            for book_id in book_ids:
                mi = db.get_metadata(book_id, get_cover=False)
                title = mi.title or "Untitled"
                pdf_path = db.format_abspath(book_id, "PDF")
                if not pdf_path or not os.path.exists(pdf_path):
                    fails.append("%s: no PDF format" % title)
                    continue
                self.gui.status_bar.show_message("Converting %s ..." % title)
                tmp = tempfile.mkdtemp(prefix=".pdfreplica-")
                kfx = os.path.join(tmp, "book.kfx")
                try:
                    proc = subprocess.run(
                        [calibre_debug, runner, "--", pdf_path, kfx, "--title", title],
                        capture_output=True, text=True)
                    if not os.path.exists(kfx):
                        tail = "\n".join((proc.stdout + proc.stderr).strip().splitlines()[-3:])
                        raise RuntimeError(tail or "no KFX produced")
                    db.add_format(book_id, "KFX", kfx, run_hooks=False)
                    ok += 1
                except Exception:
                    fails.append("%s: %s" % (title,
                                 traceback.format_exc().strip().splitlines()[-1]))
                finally:
                    shutil.rmtree(tmp, ignore_errors=True)
        finally:
            QApplication.restoreOverrideCursor()
            self.gui.status_bar.clear_message()

        try:
            self.gui.library_view.model().refresh()
        except Exception:
            pass
        msg = "Added a KFX Replica format to %d book(s)." % ok
        if fails:
            msg += "\n\nSkipped / failed:\n" + "\n".join(fails[:20])
        msg += ("\n\nCopy the book’s KFX to the Scribe over USB (documents/ folder). "
                "Do not use “Send to device” — it sends the PDF, not the KFX.")
        info_dialog(self.gui, "PDF → KFX Replica", msg, show=True)
