# macOS 实验性打包配置（CI 用）。与 build.spec 的区别：
# - 图标用 .icns（没有就省略，PyInstaller 会用默认图标）
# - 网盘引擎是 macOS 可执行文件 pan-engine（不是 .exe）
# - 许可先带上 common + windows（项目尚无 mac 专用清单），发布说明里已标注实验性
# 代码里仍有 Windows 特有的 os.startfile / DPAPI（非 Windows 时 DPAPI 直接返回明文），功能不完整。
from PyInstaller.utils.hooks import collect_data_files, collect_submodules
import os
import json

hiddenimports = collect_submodules('yt_dlp_ejs') + ['curl_cffi']
datas = [('app/fonts', 'app/fonts')] + collect_data_files('yt_dlp_ejs')

import yt_dlp.version as _ytv
work = os.environ['LD_BUILD']
datas.append((os.path.join(work, 'assets', 'build-info.txt'), '.'))
with open(os.path.join(work, 'ytdlp_version.txt'), 'w', encoding='utf-8') as _f:
    _f.write(_ytv.__version__)
datas.append((os.path.join(work, 'ytdlp_version.txt'), '.'))

from importlib import metadata as _md
_deps = {}
for _name in ('curl-cffi', 'websockets', 'requests', 'urllib3', 'certifi', 'brotli', 'mutagen', 'pycryptodomex'):
    try:
        _deps[_name] = _md.version(_name)
    except _md.PackageNotFoundError:
        pass
with open(os.path.join(work, 'bundled_deps.json'), 'w', encoding='utf-8') as _f:
    json.dump(_deps, _f)
datas.append((os.path.join(work, 'bundled_deps.json'), '.'))

# 许可：common + windows 先顶上（项目还没有 mac 专用清单）
datas += [(os.path.join('notices', name + '.txt'), 'notices') for name in ('common', 'windows')]

excludes = ['tkinter', 'unittest', 'pydoc', 'PySide6.QtNetwork', 'PySide6.QtQml', 'PySide6.QtQuick',
            'PySide6.QtSql', 'PySide6.QtTest', 'PySide6.QtXml', 'PySide6.QtOpenGL', 'PySide6.QtPdf',
            'PySide6.QtDBus', 'PySide6.QtConcurrent', 'PySide6.QtPrintSupport']

engine = os.path.join(work, 'pan-engine')
binaries = [(engine, '.')] if os.path.isfile(engine) else []
from PyInstaller.utils.hooks import collect_delvewheel_libs_directory
hiddenimports.append('zxingcpp')
datas, binaries = collect_delvewheel_libs_directory('zxingcpp', libdir_name='zxing_cpp.libs', datas=datas, binaries=binaries)

a = Analysis(['main.py'], pathex=['.'], hiddenimports=hiddenimports, datas=datas, binaries=binaries, excludes=excludes)
pyz = PYZ(a.pure)
icon = 'app/icon.icns' if os.path.isfile('app/icon.icns') else None
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name='LinkDownloader',
          icon=icon, console=False)
coll = COLLECT(exe, a.binaries, a.datas, name='链接解析下载器')
# COLLECT 只产出普通文件夹；macOS 要真正能拖进「应用程序」的 .app，必须再包一层 BUNDLE
app = BUNDLE(coll, name='链接解析下载器.app', icon=icon,
             bundle_identifier='com.linkdownloader.mac', version=os.environ.get('LD_VERSION', '0.0.0'))
