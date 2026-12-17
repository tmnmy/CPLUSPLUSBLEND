"""Generate or check the portable Blender add-on ZIP from the Python sources."""
from pathlib import Path
import hashlib
import sys
import zipfile

root = Path(__file__).resolve().parent
archive = root / 'CPLUSPLUSBLEND-2.3.0.zip'
files = {p.relative_to(root).as_posix(): p.read_bytes()
         for p in sorted((root / 'motion_guide_v2').glob('*.py'))}

if sys.argv[1:] == ['--check']:
    with zipfile.ZipFile(archive) as z:
        if len(z.namelist()) != len(files) or {n: z.read(n) for n in z.namelist()} != files:
            sys.exit('Rebuild the add-on ZIP from the current sources.')
elif len(sys.argv) == 1:
    with zipfile.ZipFile(archive, 'w') as z:
        for name, data in files.items():
            info = zipfile.ZipInfo(name)
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            z.writestr(info, data, compress_type=zipfile.ZIP_DEFLATED)
else:
    sys.exit('Usage: package_addon.py [--check]')
print(archive.name, hashlib.sha256(archive.read_bytes()).hexdigest())
