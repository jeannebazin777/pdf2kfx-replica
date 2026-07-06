#!/bin/bash
# Rebuild the installable calibre plugin zip from calibre_plugin/ + the
# top-level generator/CLI, into releases/PDF_to_Replica_KFX.zip
set -e
cd "$(dirname "$0")"
# keep the plugin's bundled copies in sync with the canonical top-level files
cp kpf_generator_replica.py calibre_plugin/kpf_generator_replica.py
cp pdf2kfx.py               calibre_plugin/pdf2kfx_runner.py
mkdir -p releases
rm -f releases/PDF_to_Replica_KFX.zip
( cd calibre_plugin && zip -r ../releases/PDF_to_Replica_KFX.zip . \
    -x '*.pyc' -x '__pycache__/*' >/dev/null )
echo "built releases/PDF_to_Replica_KFX.zip"
