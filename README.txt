音乐站 MusicDL · 说明
====================

一、这是什么
  基于本地 musicdl 的网页音乐播放器：搜索 / 播放 / 下载 / 歌词 / 收藏 / 本地 / 动态背景 / 桌面猫。
  本仓库为「源码版」，不含大体积安装包与个人数据。

二、环境要求
  1. 64 位 Windows（amd64）。
  2. Python 3.12（64 位）。
  3. 安装依赖：
       pip install musicdl
     国内网络慢可用镜像：
       pip install musicdl -i https://pypi.tuna.tsinghua.edu.cn/simple

三、启动
  方式 A（最简单）：在本目录打开终端，运行
       python app.py
     然后浏览器访问 http://127.0.0.1:8771/
  方式 B：双击 start.bat（后台启动并自动打开浏览器）；stop.bat 停止。
  方式 C：自己打包 exe（可选）：
       pip install pyinstaller
       pyinstaller --onefile --windowed --name MusicDL launcher.py
     生成的 MusicDL.exe 需与 app.py、player.html 等同目录。

四、端口
  默认 8771，程序会自动清掉旧的占用进程（单实例）。
  改端口：设环境变量 MUSICDL_PLAYER_PORT
     PowerShell:  $env:MUSICDL_PLAYER_PORT="8772"; python app.py

五、音源说明
  - 酷我 / 咪咕：无需配置即可搜索、播放、下载。
  - 网易云：需登录 cookie（双击 cookie_tool.bat 填入）。
  - QQ音乐：部分网络下接口返回 0 条，属接口/网络层问题。
  - 改 cookie 不用重启，回播放器重新搜索即可生效。

六、界面操作速记
  - 空格 播放/暂停；← / → 快退/快进 5 秒；↑ / ↓ 音量；PageUp 上一曲；PageDown 下一曲。
  - 结果行 ⬇ 下载到 downloads\；♥ 收藏；＋ 加入自建歌单。
  - 右侧标签：搜索结果 / 我的收藏 / 自建歌单 / 本地（离线播放已下载文件）。
  - 歌词区竖滑块：拖动微调歌词上下位置，双击复位。
  - ❄ 雪：开关雪花背景。

七、目录结构（本仓库）
  app.py                 后端服务
  player.html            前端界面（改它只需刷新浏览器，不用重启）
  launcher.py            可选：打包 MusicDL.exe 的源码
  start.bat / stop.bat   启动 / 停止服务
  cookie_tool.py / .bat  音源 cookie 图形管理工具
  cat.png / default_cover.ico  装饰猫 / 默认封面
  setup.bat              离线一键安装脚本（需另备 Python 安装包与 musicdl 离线包，见第八条）
  README.txt             本说明

八、离线 / 便携版（可选）
  本仓库不含 python 安装包、musicdl 离线 wheel、MusicDL.exe 等大文件。
  如需「换机免联网一键装」的便携包：另准备 python-3.12.10-amd64.exe 与 musicdl_offline_install\，
  连同本目录打包放到 GitHub Releases；解压后双击 setup.bat 即可（它会装 Python→离线装 musicdl→启动）。

九、隐私
  cookies.json、downloads\ 含个人登录凭据 / 版权内容，默认被 .gitignore 排除，请勿提交。

十、卸载
  - pip uninstall musicdl
  - 删除本目录（先备份 downloads\ 里想留的歌）。
