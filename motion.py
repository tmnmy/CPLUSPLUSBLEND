from pathlib import Path
import os, sys, shutil, subprocess
base = Path(__file__).resolve().parent
repo = base / "cpp-motion-guide"
tools = base / "Outils"
os.environ["PATH"] = str(tools) + os.pathsep + os.environ["PATH"]
sys.path.insert(0, str(repo))
import guide


def windows():
    local_zig=tools / "zig" / "zig.exe"
    zig=os.environ.get("ZIG") or (str(local_zig) if local_zig.is_file() else shutil.which("zig"))
    if not zig:
        sys.exit("Zig 0.14.1 introuvable. Voir README.md.")
    os.environ["ZIG"]=zig
    os.environ.setdefault("ZIG_GLOBAL_CACHE_DIR",str(repo / ".build" / "zig-cache"))
    # Keep the original engine untouched and let guide.py hash the portable build script.
    local = repo / ".build" / "zig-engine"
    local.mkdir(parents=True,exist_ok=True)
    for f in guide.engine.iterdir():
        if f.is_file() and f.name != "compile.cmd":
            shutil.copyfile(f,local / f.name)
    shutil.copyfile(tools / "compile.cmd",local / "compile.cmd")
    guide.engine = local
    if len(sys.argv)==4 and sys.argv[1]=="--bridge":
        target,_=guide.build(sys.argv[2])
        dst=Path(sys.argv[3]).resolve()
        dst.mkdir(parents=True,exist_ok=False)
        subprocess.run([target,"--bridge"],cwd=dst,check=True)
    else:
        guide.main()


def main():
    if sys.platform == "win32":
        return windows()
    if sys.platform == "darwin":
        import mac_guide
        renderer = os.environ.get("CPLUSPLUSBLEND_RENDERER")
        if renderer and not any(arg.split("=")[0] == "--renderer" for arg in sys.argv):
            sys.argv.extend(["--renderer", renderer])
        return mac_guide.main()
    raise RuntimeError("C++BLEND prend en charge Windows et macOS.")


try:
    main()
except (OSError, RuntimeError, ValueError, subprocess.CalledProcessError) as e:
    sys.exit(str(e))
