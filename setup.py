from pathlib import Path
from io import BytesIO
import argparse, functools, gzip, hashlib, http.server, re, socket, stat, tarfile, threading, urllib.request, webbrowser

ROOT = Path(__file__).resolve().parent
ASSETS = ROOT / "assets"
NPM = "https://registry.npmjs.org/v86/-/v86-0.5.494.tgz"
DEB = "https://deb.debian.org/debian/pool/main/b/busybox/busybox-static_1.35.0-4+deb12u1+b1_i386.deb"
BIOS = "https://raw.githubusercontent.com/copy/v86/master/bios/"
KERNEL = "https://i.copy.sh/buildroot-bzimage68.bin"

def save(path, data):
    temp = path.with_suffix(path.suffix + ".part")
    temp.write_bytes(data)
    temp.replace(path)

def fetch(url):
    print("Downloading", url.rsplit("/", 1)[-1], flush=True)
    request = urllib.request.Request(url, headers={"User-Agent":"Codernormie-Browser-PC/1.0"})
    with urllib.request.urlopen(request, timeout=45) as response:
        return response.read()

def busybox(data):
    if data[:8] != b"!<arch>\n":
        raise ValueError("Invalid Debian archive")
    pos = 8
    while pos + 60 <= len(data):
        header = data[pos:pos + 60]
        size = int(header[48:58].strip())
        if header[:16].strip().startswith(b"data.tar"):
            with tarfile.open(fileobj=BytesIO(data[pos+60:pos+60+size]), mode="r:*") as t:
                member = next(m for m in t.getmembers() if m.isfile() and m.name.endswith("/bin/busybox"))
                return t.extractfile(member).read()
        pos += 60 + size + size % 2
    raise ValueError("BusyBox archive has no payload")

def initramfs(box):
    data = bytearray()
    def entry(name, mode, payload=b"", major=0, minor=0):
        name = name.encode() + b"\0"
        fields = [len(data)+1, mode, 0, 0, 2 if stat.S_ISDIR(mode) else 1, 0, len(payload), 0, 0, major, minor, len(name), 0]
        data.extend(b"070701" + "".join(f"{x:08x}" for x in fields).encode() + name)
        data.extend(b"\0" * (-len(data) % 4))
        data.extend(payload)
        data.extend(b"\0" * (-len(data) % 4))
    for directory in ("bin","dev","proc","sys","tmp","etc"):
        entry(directory, stat.S_IFDIR | (0o1777 if directory == "tmp" else 0o755))
    entry("dev/console", stat.S_IFCHR | 0o600, major=5, minor=1)
    entry("dev/null", stat.S_IFCHR | 0o666, major=1, minor=3)
    entry("bin/busybox", stat.S_IFREG | 0o755, box)
    entry("bin/sh", stat.S_IFLNK | 0o777, b"busybox")
    for name, dest in [("init.sh","init"), ("codernormie.sh","bin/codernormie")]:
        entry(dest, stat.S_IFREG | 0o755, (ROOT / "guest" / name).read_text(encoding="utf-8").encode())
    entry("etc/passwd", stat.S_IFREG | 0o644, b"root:x:0:0:root:/:/bin/sh\n")
    entry("TRAILER!!!", 0)
    return gzip.compress(bytes(data), mtime=0)

def prepare(rebuild):
    ASSETS.mkdir(exist_ok=True)
    if not all((ASSETS / n).is_file() for n in ("libv86.js","v86.wasm","v86-fallback.wasm")):
        with tarfile.open(fileobj=BytesIO(fetch(NPM)), mode="r:gz") as t:
            for n in ("libv86.js","v86.wasm","v86-fallback.wasm"):
                save(ASSETS / n, t.extractfile("package/build/" + n).read())
            save(ASSETS / "v86-LICENSE.txt", t.extractfile("package/LICENSE").read())
    for name, url in [("seabios.bin",BIOS+"seabios.bin"),("vgabios.bin",BIOS+"vgabios.bin"),("bzimage",KERNEL)]:
        if not (ASSETS/name).is_file():
            save(ASSETS/name, fetch(url))
    cache = ROOT / ".busybox-i386"
    if not cache.is_file():
        save(cache, busybox(fetch(DEB)))
    ramdisk = ASSETS / "initramfs.cpio.gz"
    if rebuild or not ramdisk.is_file() or any(p.stat().st_mtime > ramdisk.stat().st_mtime for p in (ROOT/"guest").glob("*.sh")):
        print("Building guest filesystem", flush=True)
        save(ramdisk, initramfs(cache.read_bytes()))

class Handler(http.server.SimpleHTTPRequestHandler):
    extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map, ".wasm": "application/wasm", ".js": "text/javascript"}
    allowed = {"/", "/index.html", "/app.js", "/style.css", *("/assets/"+a for a in ("libv86.js","v86.wasm","v86-fallback.wasm","seabios.bin","vgabios.bin","bzimage","initramfs.cpio.gz"))}
    def send_head(self):
        if self.path.split("?", 1)[0] not in self.allowed:
            self.send_error(404)
            return None
        return super().send_head()
    def end_headers(self):
        self.send_header("Cache-Control", "no-cache")
        self.send_header("X-Content-Type-Options", "nosniff")
        super().end_headers()

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8766)
    parser.add_argument("--bind", default="127.0.0.1", help="For Android testing, use the PC's private Wi-Fi IP address")
    parser.add_argument("--no-browser", action="store_true")
    parser.add_argument("--prepare-only", action="store_true")
    parser.add_argument("--rebuild", action="store_true")
    args = parser.parse_args()
    prepare(args.rebuild)
    if args.prepare_only:
        return
    with http.server.ThreadingHTTPServer((args.bind,args.port), functools.partial(Handler, directory=str(ROOT))) as server:
        url = f"http://{args.bind}:{server.server_port}/"
        print(f"Browser PC: {url}\nCtrl+C stops the local file server.", flush=True)
        if not args.no_browser:
            threading.Timer(0.1, webbrowser.open, args=[url]).start()
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass

if __name__ == "__main__":
    main()
