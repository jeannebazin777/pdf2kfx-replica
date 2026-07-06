#!/usr/bin/env python
"""PDF -> KFX Print Replica — Calibre GUI plugin.

Batch-converts selected PDF books in the library into stylus-writable KFX
Print Replica (full-screen pen input on Kindle Scribe), and attaches the KFX
as a new format on each book. Uses the book's Calibre title/author metadata.

Requires the "KFX Output" plugin to be installed (its kfxlib does the final
KPF -> KFX serialization).
"""
from calibre.customize import InterfaceActionBase


class PDFReplicaPlugin(InterfaceActionBase):
    name = "PDF to Replica KFX"
    description = ("Convert PDF books to stylus-writable KFX Print Replica "
                  "for Kindle Scribe (batch).")
    supported_platforms = ["windows", "osx", "linux"]
    author = "kabonix"
    version = (1, 0, 0)
    minimum_calibre_version = (5, 0, 0)

    actual_plugin = "calibre_plugins.pdf_replica_plugin.ui:PDFReplicaAction"

    def is_customizable(self):
        return False
