"""Run in system Python. Never import bpy in this process."""
import sys, subprocess, hashlib, os
from pathlib import Path
root=Path.cwd()
script,mode,folder,out=sys.argv[1:]
if mode=='push':
    sys.exit(subprocess.call([sys.executable,script,folder,'--info']))
dest=Path(out)
subprocess.run([sys.executable,script,'--bridge',folder,out],check=True)
previous=root/'MotionBridgeV2'/'Cache'/folder
existing=sorted((p.parent for p in previous.glob('*/ready')),key=lambda p:p.stat().st_mtime,reverse=True)
def digest(path):
    # The system Python supplied with Apple command line tools may predate 3.11.
    h=hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda:f.read(1048576),b''):h.update(chunk)
    return h.digest()
if existing:
    for p in dest.iterdir():
        if p.suffix not in ('.mdd','.bin'):continue
        other=existing[0]/p.name
        try:
            if other.stat().st_size==p.stat().st_size and digest(other)==digest(p):
                link=p.with_suffix('.shared')
                os.link(other,link)
                os.replace(link,p)
        except OSError:pass
