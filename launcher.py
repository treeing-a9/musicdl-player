# -*- coding: utf-8 -*-
"""MusicDL 启动器：后台拉起 app.py 服务并打开浏览器。可被 PyInstaller 打包成 MusicDL.exe。"""
import os
import sys
import time
import socket
import shutil
import subprocess
import webbrowser


def base_dir():
    if getattr(sys, "frozen", False):
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.dirname(os.path.abspath(__file__))


BASE = base_dir()
APP = os.path.join(BASE, "app.py")
PORT = int(os.environ.get("MUSICDL_PLAYER_PORT", "8771"))


def port_open():
    s = socket.socket()
    s.settimeout(0.5)
    try:
        return s.connect_ex(("127.0.0.1", PORT)) == 0
    except Exception:
        return False
    finally:
        try:
            s.close()
        except Exception:
            pass


def find_python():
    cands = [
        r"C:\Users\Administrator\AppData\Local\Programs\Python\Python312\pythonw.exe",
        shutil.which("pythonw"),
        shutil.which("python"),
    ]
    for c in cands:
        if c and os.path.exists(c):
            return c
    return "pythonw"


def main():
    if not os.path.isfile(APP):
        # 找不到 app.py，提示后退出
        try:
            import ctypes
            ctypes.windll.user32.MessageBoxW(0, "未找到 app.py：\n" + APP, "MusicDL 启动器", 0x10)
        except Exception:
            pass
        return
    if not port_open():
        py = find_python()
        flags = 0x00000008 if os.name == "nt" else 0  # DETACHED_PROCESS
        try:
            subprocess.Popen([py, APP], cwd=BASE, creationflags=flags, close_fds=True)
        except Exception:
            subprocess.Popen([py, APP], cwd=BASE)
        for _ in range(60):
            time.sleep(0.25)
            if port_open():
                break
    webbrowser.open("http://127.0.0.1:%d/" % PORT)


if __name__ == "__main__":
    main()
