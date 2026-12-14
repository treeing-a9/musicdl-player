音乐站 MusicDL · 安装与使用说明
==================================

一、这是什么
  基于本地 musicdl 的网页音乐播放器（搜索/播放/下载/歌词/收藏/本地/动态背景/桌面猫）。
  整个 C:\MusicDL 是一个自包含的可移植目录，请整体拷贝，不要只拷单个 exe。

二、前提条件（重要）
  1. 64 位 Windows（amd64）。
  2. Python 3.12 64 位（离线包是 cp312/win_amd64，版本/位数不符会装不上）。
     —— 本目录已自带 python-3.12.10-amd64.exe，可离线安装。

三、推荐：一键安装
  直接双击  setup.bat
  它会自动完成：
    1) 若没有 Python，静默安装 python-3.12.10-amd64.exe（自动加入 PATH）；
    2) 从 musicdl_offline_install 离线安装 musicdl（已装则跳过）；
    3) 启动 MusicDL.exe（拉起服务并打开浏览器）。
  若提示找不到 Python：新开一个终端再运行 setup.bat（PATH 需刷新）。

四、手动安装步骤
  1. 双击 python-3.12.10-amd64.exe，务必勾选 “Add python.exe to PATH”，安装。
     装完请“新开一个终端”（旧终端 PATH 不刷新）。
  2. 进入 musicdl_offline_install 文件夹，双击 install.bat（离线装 musicdl）。
  3. 双击 MusicDL.exe 启动播放器（或 start.bat 启动 / stop.bat 停止）。

五、启动与访问
  - 双击 MusicDL.exe 或 start.bat 后，浏览器自动打开： http://127.0.0.1:8771/
  - 默认端口 8771；程序会自动清掉旧的占用进程（单实例）。
  - 想改端口：设环境变量 MUSICDL_PLAYER_PORT（cmd: set MUSICDL_PLAYER_PORT=8772&& ...）。
  - 首次运行 exe 若弹“Windows 已保护你的电脑”：点“仍要运行”；个别杀软误报请加白名单。

六、音源说明
  - 酷我 / 咪咕：无需配置即可搜索、播放、下载。
  - 网易云：需登录 cookie 才能搜到结果。
  - QQ音乐：本机网络下接口常返回 0 条，cookie 也未必能救（属接口/网络层问题）。
  - 配置 cookie：双击 cookie_tool.bat，选音源，粘贴浏览器登录后复制的整串 cookie，保存。
    改 cookie 不用重启，回播放器重新搜索即可生效。

七、界面操作速记
  - 空格 播放/暂停；← / → 快退/快进 5 秒；↑ / ↓ 音量；PageUp 上一曲；PageDown 下一曲。
  - 结果行 ⬇ 下载到 downloads\；♥ 收藏；＋ 加入自建歌单。
  - 右侧标签：搜索结果 / 我的收藏 / 自建歌单 / 本地（本地=直接播放已下载文件，离线可听）。
  - 歌词区右侧竖滑块：拖动微调歌词上下位置，双击复位。
  - ❄ 雪：开关雪花背景。

八、验证安装是否成功
  - 终端执行： python --version   （应显示 3.12.x）
  - 终端执行： pip show musicdl    （应显示 Version: 2.14.2）
  - 浏览器打开 http://127.0.0.1:8771/ 能看到界面、能搜索播放。

九、目录结构
  app.py                 后端服务
  player.html            前端界面（改它只需刷新浏览器，不用重启）
  MusicDL.exe            一键启动器（需与上面文件同目录）
  launcher.py            MusicDL.exe 的源码（重新打包用）
  start.bat / stop.bat   手动启动 / 停止服务
  setup.bat              一键初始化（装Python→装musicdl→启动）
  python-3.12.10-amd64.exe  Python 安装包
  musicdl_offline_install\   musicdl 及依赖的离线包 + install.bat
  cookie_tool.py / .bat      音源 cookie 图形管理工具
  cookies.json               各音源 cookie 配置
  cat.png / default_cover.ico  装饰猫 / 默认封面
  downloads\                 下载的歌曲（想保留请先备份）

十、卸载
  - pip uninstall musicdl
  - 删除 C:\MusicDL 文件夹（先备份 downloads\ 里想留的歌）。
