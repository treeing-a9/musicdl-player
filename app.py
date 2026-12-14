# -*- coding: utf-8 -*-
"""
MusicDL 音乐站 (本地网页播放器) 后端
- 复用已安装的 musicdl 作为搜索/下载后端
- 仅用 Python 标准库 http.server + requests
运行: python app.py   然后浏览器打开 http://127.0.0.1:8771
"""
import os
import time
import json
import threading
import traceback
import urllib.parse
import re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from concurrent.futures import ThreadPoolExecutor, as_completed, TimeoutError as FTimeout

import requests
from musicdl import musicdl as _musicdl_mod

MusicClient = _musicdl_mod.MusicClient

HOST = "127.0.0.1"
PORT = int(os.environ.get("MUSICDL_PLAYER_PORT", "8771"))
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DOWNLOAD_DIR = os.path.join(BASE_DIR, "downloads")
os.makedirs(DOWNLOAD_DIR, exist_ok=True)

SEARCH_DEADLINE = float(os.environ.get("MUSICDL_SEARCH_DEADLINE", "22"))
PER_SOURCE_CONNECT, PER_SOURCE_READ = 6, 12
SEARCH_LOCK = threading.Lock()

COOKIES_FILE = os.path.join(BASE_DIR, "cookies.json")


def _load_cookies():
    """每次搜索现读 cookies.json，改完即生效，无需重启。"""
    try:
        with open(COOKIES_FILE, "r", encoding="utf-8") as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except Exception:
        return {}

# 音源（含 JOOX）
AVAILABLE_SOURCES = [
    ("NeteaseMusicClient", "网易云", "NetEase"),
    ("QQMusicClient", "QQ音乐", "QQ Music"),
    ("KugouMusicClient", "酷狗", "Kugou"),
    ("KuwoMusicClient", "酷我", "Kuwo"),
    ("MiguMusicClient", "咪咕", "Migu"),
    ("JooxMusicClient", "JOOX", "JOOX"),
    ("QianqianMusicClient", "千千", "Qianqian"),
    ("SodaMusicClient", "汽水", "Soda"),
    ("BilibiliMusicClient", "B站", "Bilibili"),
]
DEFAULT_SOURCES = ["NeteaseMusicClient", "QQMusicClient", "KuwoMusicClient", "KugouMusicClient", "MiguMusicClient"]

CT = {
    "mp3": "audio/mpeg", "flac": "audio/flac", "m4a": "audio/mp4", "mp4": "audio/mp4",
    "wav": "audio/wav", "aac": "audio/aac", "ogg": "audio/ogg", "opus": "audio/ogg", "ape": "audio/x-ape",
}

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"

LOCK = threading.Lock()
SONGSTORE = {}
CURRENT_CLIENT = None
_counter = [0]


def _new_id():
    _counter[0] += 1
    return str(_counter[0])


def _list_local():
    exts = (".mp3", ".flac", ".m4a", ".wav", ".aac", ".ogg", ".opus")
    out = []
    try:
        for n in sorted(os.listdir(DOWNLOAD_DIR), key=lambda x: os.path.getmtime(os.path.join(DOWNLOAD_DIR, x)), reverse=True):
            fp = os.path.join(DOWNLOAD_DIR, n)
            if os.path.isfile(fp) and n.lower().endswith(exts):
                out.append({"name": n, "size": os.path.getsize(fp), "mtime": int(os.path.getmtime(fp))})
    except Exception:
        pass
    return out


def _row(sid, song):
    src = str(getattr(song, "source", "") or "")
    url = getattr(song, "download_url", None)
    cover = getattr(song, "cover_url", None) or ""
    lyric = getattr(song, "lyric", None) or ""
    return {
        "id": sid,
        "song_name": getattr(song, "song_name", "") or "",
        "singers": str(getattr(song, "singers", "") or ""),
        "album": getattr(song, "album", "") or "",
        "ext": str(getattr(song, "ext", "") or "").lstrip("."),
        "file_size": getattr(song, "file_size", "") or "",
        "duration": str(getattr(song, "duration", "") or ""),
        "source": src,
        "cover": cover if isinstance(cover, str) else "",
        "playable": isinstance(url, str) and url.startswith("http"),
        "downloadable": bool(getattr(song, "with_valid_download_url", True)),
        "has_lyric": bool(lyric),
    }


def do_search(keyword, sources, per_source):
    global CURRENT_CLIENT
    per_source = max(1, min(int(per_source or 20), 50))
    cookies = _load_cookies()
    cfg = {}
    for s in sources:
        c = {"work_dir": DOWNLOAD_DIR, "max_retries": 1, "search_size_per_source": per_source, "disable_print": True}
        ck = str(cookies.get(s, "") or "").strip()
        if ck:
            c["default_search_cookies"] = ck
            c["default_parse_cookies"] = ck
            c["default_download_cookies"] = ck
        cfg[s] = c
    ro = {s: {"timeout": (PER_SOURCE_CONNECT, PER_SOURCE_READ)} for s in sources}
    client = MusicClient(music_sources=sources, init_music_clients_cfg=cfg, requests_overrides=ro)
    active = [s for s in sources if s in client.music_clients]
    results = {}
    slow = []
    ex = ThreadPoolExecutor(max_workers=max(1, min(len(active), 10)))
    futs = {ex.submit(client.music_clients[s].search, keyword=keyword, num_threadings=3, request_overrides=ro.get(s, {})): s for s in active}
    try:
        for f in as_completed(futs, timeout=SEARCH_DEADLINE):
            s = futs[f]
            try:
                results[s] = f.result() or []
            except Exception:
                results[s] = []
    except FTimeout:
        for f, s in futs.items():
            if f.done():
                results.setdefault(s, [])
                try:
                    results[s] = f.result() or []
                except Exception:
                    results[s] = []
            else:
                slow.append(s)
    finally:
        ex.shutdown(wait=False)
    rows = []
    with LOCK:
        SONGSTORE.clear()
        CURRENT_CLIENT = client
        for _src, songs in results.items():
            for song in (songs or []):
                sid = _new_id()
                SONGSTORE[sid] = song
                rows.append(_row(sid, song))
    return rows, {"slow_sources": slow, "total_sources": len(active)}


def do_download(ids):
    with LOCK:
        client = CURRENT_CLIENT
        if client is None:
            raise RuntimeError("请先搜索")
        songs = []
        for i in ids:
            s = SONGSTORE.get(str(i))
            if s is not None:
                s.work_dir = DOWNLOAD_DIR
                songs.append(s)
        if not songs:
            return []
        downloaded = client.download(song_infos=songs) or []
        return [{"name": os.path.basename(str(getattr(x, "save_path", "") or "")), "song_name": getattr(x, "song_name", "")} for x in downloaded if getattr(x, "save_path", None)]


def get_lyric(sid):
    with LOCK:
        song = SONGSTORE.get(str(sid))
    if song is None:
        return ""
    return getattr(song, "lyric", None) or ""


def _stream_target(sid):
    with LOCK:
        song = SONGSTORE.get(str(sid))
    if song is None:
        return None
    url = getattr(song, "download_url", None)
    if not (isinstance(url, str) and url.startswith("http")):
        return None
    headers = dict(getattr(song, "default_download_headers", {}) or {})
    headers.setdefault("User-Agent", UA)
    cookies = dict(getattr(song, "default_download_cookies", {}) or {})
    ext = str(getattr(song, "ext", "") or "").lstrip(".").lower()
    return url, headers, cookies, ext


def _safe_url(u):
    try:
        p = urllib.parse.urlparse(u)
        return p.scheme in ("http", "https")
    except Exception:
        return False


# ---------- 读取前端页面 ----------
def _page():
    p = os.path.join(BASE_DIR, "player.html")
    with open(p, "r", encoding="utf-8") as f:
        return f.read()


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _json(self, code, obj):
        self._send(code, json.dumps(obj, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8")

    def _send(self, code, data, ctype, extra=None):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(data)

    def _read_json(self):
        try:
            n = int(self.headers.get("Content-Length", 0) or 0)
            raw = self.rfile.read(n) if n else b"{}"
            return json.loads(raw.decode("utf-8") or "{}")
        except Exception:
            return {}

    def _qs(self):
        q = self.path.split("?", 1)[1] if "?" in self.path else ""
        d = {}
        for kv in q.split("&"):
            k, _, v = kv.partition("=")
            if k:
                d[k] = urllib.parse.unquote(v)
        return d

    def _stream(self, sid):
        t = _stream_target(sid)
        if not t:
            self._json(404, {"error": "no stream"}); return
        url, headers, cookies, ext = t
        rng = self.headers.get("Range")
        up = dict(headers)
        if rng:
            up["Range"] = rng
        try:
            resp = requests.get(url, headers=up, cookies=cookies or None, stream=True, timeout=(10, 60))
        except Exception as e:
            self._json(502, {"error": "upstream: %s" % e}); return
        if resp.status_code not in (200, 206):
            resp.close(); self._json(502, {"error": "upstream %s" % resp.status_code}); return
        ctype = resp.headers.get("Content-Type") or CT.get(str(ext), "application/octet-stream")
        self.send_response(206 if resp.status_code == 206 else 200)
        self.send_header("Content-Type", ctype)
        self.send_header("Accept-Ranges", "bytes")
        for h in ("Content-Length", "Content-Range"):
            if resp.headers.get(h):
                self.send_header(h, resp.headers[h])
        self.end_headers()
        try:
            for chunk in resp.iter_content(chunk_size=64 * 1024):
                if chunk:
                    self.wfile.write(chunk)
        except Exception:
            pass
        finally:
            resp.close()

    def _img(self, url):
        if not url or not _safe_url(url):
            self._json(400, {"error": "bad url"}); return
        try:
            resp = requests.get(url, headers={"User-Agent": UA, "Referer": "https://music.qq.com/"}, stream=True, timeout=(8, 20))
        except Exception as e:
            self._json(502, {"error": "%s" % e}); return
        if resp.status_code != 200:
            resp.close(); self._json(resp.status_code if resp.status_code < 500 else 502, {"error": "upstream %s" % resp.status_code}); return
        ctype = resp.headers.get("Content-Type") or "image/jpeg"
        data = resp.content
        resp.close()
        self._send(200, data, ctype, {"Cache-Control": "public, max-age=86400"})

    def _serve_static(self, name):
        fp = os.path.join(BASE_DIR, name)
        if not os.path.isfile(fp):
            self._json(404, {"error": "not found"}); return
        ext = name.rsplit(".", 1)[-1].lower()
        ctype = {"ico": "image/x-icon", "png": "image/png", "jpg": "image/jpeg", "jpeg": "image/jpeg", "svg": "image/svg+xml"}.get(ext, "application/octet-stream")
        with open(fp, "rb") as f:
            data = f.read()
        self._send(200, data, ctype, {"Cache-Control": "public, max-age=3600"})

    def _file(self, name):
        name = os.path.basename(name or "")
        fp = os.path.join(DOWNLOAD_DIR, name)
        if not name or not os.path.isfile(fp):
            self._json(404, {"error": "not found"}); return
        ext = name.rsplit(".", 1)[-1].lower()
        ctype = CT.get(ext, "application/octet-stream")
        fsize = os.path.getsize(fp)
        start, end, status = 0, fsize - 1, 200
        rng = self.headers.get("Range")
        if rng:
            m = re.search(r"bytes=(\d*)-(\d*)", rng)
            if m:
                s, e = m.group(1), m.group(2)
                start = int(s) if s else 0
                end = int(e) if e else fsize - 1
                status = 206
        length = max(0, end - start + 1)
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Length", str(length))
        if status == 206:
            self.send_header("Content-Range", "bytes %d-%d/%d" % (start, end, fsize))
        self.end_headers()
        try:
            with open(fp, "rb") as f:
                f.seek(start)
                remaining = length
                while remaining > 0:
                    chunk = f.read(min(65536, remaining))
                    if not chunk:
                        break
                    self.wfile.write(chunk)
                    remaining -= len(chunk)
        except Exception:
            pass

    def do_GET(self):
        base = self.path.split("?")[0]
        if base in ("/", "/index.html", "/player"):
            try:
                self._send(200, _page().encode("utf-8"), "text/html; charset=utf-8")
            except Exception as e:
                self._send(500, ("page load error: %s" % e).encode("utf-8"), "text/plain; charset=utf-8")
        elif base == "/api/config":
            self._json(200, {"sources": [[v[0], v[1], v[2]] for v in AVAILABLE_SOURCES], "defaults": DEFAULT_SOURCES, "download_dir": DOWNLOAD_DIR})
        elif base == "/api/lyric":
            self._json(200, {"lyric": get_lyric(self._qs().get("id", ""))})
        elif base == "/stream":
            self._stream(self._qs().get("id", ""))
        elif base == "/img":
            self._img(self._qs().get("url", ""))
        elif base == "/default_cover.ico":
            self._serve_static("default_cover.ico")
        elif base == "/cat.png":
            self._serve_static("cat.png")
        elif base == "/api/localfiles":
            self._json(200, {"files": _list_local()})
        elif base == "/file":
            self._file(self._qs().get("name", ""))
        elif base == "/health":
            self._json(200, {"ok": True, "port": PORT})
        else:
            self._json(404, {"error": "not found"})

    def do_POST(self):
        base = self.path.split("?")[0]
        body = self._read_json()
        try:
            if base == "/api/search":
                keyword = str(body.get("keyword", "")).strip()
                sources = body.get("sources") or DEFAULT_SOURCES
                per_source = body.get("per_source", 20)
                if not keyword:
                    self._json(400, {"error": "缺少关键词"}); return
                if not SEARCH_LOCK.acquire(blocking=False):
                    self._json(429, {"error": "上一次搜索仍在进行，请稍候"}); return
                try:
                    t0 = time.time()
                    rows, meta = do_search(keyword, sources, per_source)
                    meta["elapsed"] = round(time.time() - t0, 1)
                    self._json(200, {"rows": rows, "meta": meta})
                finally:
                    SEARCH_LOCK.release()
            elif base == "/api/download":
                self._json(200, {"files": do_download(body.get("ids") or [])})
            else:
                self._json(404, {"error": "not found"})
        except Exception as e:
            traceback.print_exc()
            self._json(500, {"error": "%s: %s" % (type(e).__name__, e)})


def _free_port(port):
    """启动前：找到监听该端口、且属于 python/pythonw 的旧进程并结束，避免端口冲突。"""
    import subprocess, re
    try:
        out = subprocess.check_output(["netstat", "-ano", "-p", "TCP"], text=True, errors="ignore")
    except Exception:
        return
    pids = set()
    for line in out.splitlines():
        m = re.search(r"TCP\s+\S+:%d\s+\S+\s+LISTENING\s+(\d+)" % port, line)
        if m:
            pids.add(m.group(1))
    me = str(os.getpid())
    for pid in pids:
        if pid == me:
            continue
        try:
            info = subprocess.check_output(["tasklist", "/FI", "PID eq " + pid, "/FO", "CSV", "/NH"], text=True, errors="ignore")
        except Exception:
            info = ""
        if re.search(r"pythonw?\.exe", info, re.I):
            try:
                subprocess.call(["taskkill", "/F", "/PID", pid], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                print("已结束占用 %d 端口的旧进程 PID=%s" % (port, pid))
            except Exception:
                pass


def main():
    _free_port(PORT)
    print("MusicDL Player on http://%s:%d  downloads=%s" % (HOST, PORT, DOWNLOAD_DIR))
    srv = ThreadingHTTPServer((HOST, PORT), Handler)
    srv.daemon_threads = True
    srv.serve_forever()


if __name__ == "__main__":
    main()
