# -*- coding: utf-8 -*-
"""
音源 Cookie 管理器（tkinter，无第三方依赖）
- 编辑同目录 cookies.json 里各音源的 cookie
- 播放器 app.py 每次搜索都会现读 cookies.json，保存后无需重启即生效
运行: pythonw cookie_tool.py  （或双击 cookie_tool.bat）
"""
import json
import os
import tkinter as tk
from tkinter import ttk

BASE = os.path.dirname(os.path.abspath(__file__))
CFG = os.path.join(BASE, "cookies.json")

SOURCES = [
    ("QQMusicClient", "QQ音乐"),
    ("NeteaseMusicClient", "网易云音乐"),
    ("KugouMusicClient", "酷狗音乐"),
    ("KuwoMusicClient", "酷我音乐"),
    ("MiguMusicClient", "咪咕音乐"),
    ("JooxMusicClient", "JOOX"),
    ("SodaMusicClient", "汽水音乐"),
    ("QianqianMusicClient", "千千音乐"),
    ("BilibiliMusicClient", "B站音乐"),
]
LABEL = dict(SOURCES)
ID_BY_LABEL = {l: s for s, l in SOURCES}


def load():
    try:
        with open(CFG, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def save(data):
    with open(CFG, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


root = tk.Tk()
root.title("音源 Cookie 管理器")
root.geometry("660x540")

data = load()

top = tk.Frame(root)
top.pack(fill="x", padx=12, pady=10)
tk.Label(top, text="选择音源：").pack(side="left")
var = tk.StringVar(value=LABEL[SOURCES[0][0]])
combo = ttk.Combobox(top, textvariable=var, state="readonly", width=16, values=[l for _, l in SOURCES])
combo.pack(side="left", padx=8)
hint = tk.Label(top, text="（从浏览器登录后复制整串 cookie 粘贴到下方）", fg="#888")
hint.pack(side="left")

box = tk.Text(root, wrap="word", height=18)
box.pack(fill="both", expand=True, padx=12, pady=4)

status = tk.StringVar(value="就绪")
tk.Label(root, textvariable=status, anchor="w", fg="#555").pack(fill="x", padx=12)

btns = tk.Frame(root)
btns.pack(pady=10)


def cur_id():
    return ID_BY_LABEL.get(var.get(), SOURCES[0][0])


def refresh(*_):
    box.delete("1.0", "end")
    box.insert("1.0", data.get(cur_id(), ""))
    filled = [l for s, l in SOURCES if (data.get(s) or "").strip()]
    status.set("已配置 cookie 的音源：" + ("、".join(filled) if filled else "（无）"))


combo.bind("<<ComboboxSelected>>", refresh)


def do_save():
    data[cur_id()] = box.get("1.0", "end").strip()
    save(data)
    refresh()
    status.set("已保存「" + LABEL[cur_id()] + "」——播放器下次搜索自动生效，无需重启")


def do_clear():
    data[cur_id()] = ""
    save(data)
    refresh()
    status.set("已清空「" + LABEL[cur_id()] + "」")


tk.Button(btns, text="保存", command=do_save, width=12).pack(side="left", padx=6)
tk.Button(btns, text="清空该音源", command=do_clear, width=12).pack(side="left", padx=6)
tk.Button(btns, text="打开所在目录", command=lambda: os.startfile(BASE), width=16).pack(side="left", padx=6)

refresh()
root.mainloop()
