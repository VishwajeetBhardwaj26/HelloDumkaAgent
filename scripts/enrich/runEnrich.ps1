$ErrorActionPreference = "Stop"

$RootDir = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
python (Join-Path $RootDir "scripts\enrich\enrichVendorSearch.py") @args
