CGRU Windows release zip notes
==============================

Create:
  make_archives.sh uses: 7za a -r -y -tzip ...

Patch a file inside an existing release zip (e.g. af.py without a new version):
  patch_zip.cmd archives\cgru.X.Y.Z.windows-x64.zip --in-place ^
    --replace cgru.X.Y.Z.windows-x64/afanasy/python/af.py=..\..\afanasy\python\af.py

  or: python patch_zip.py ...

DO NOT use:
  - .NET System.IO.Compression ZipArchive Update
  - Expand-Archive then re-zip with Windows "tar -a"
  Those can turn empty __init__.py into bytes 03 00; Keeper then fails
  (SyntaxError: source code string cannot contain null bytes).
