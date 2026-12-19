"""CI 构建前把私密文件从环境变量还原到工作区。

这些文件被 .gitignore 排除、不能进仓库，本地打包时放在项目里；
CI 上由 GitHub Secrets 提供，运行本脚本写回 build.gradle.kts / build_release.py 期望的路径。
用法：python tools/ci_secrets.py [android|windows]
  不给参数 = 全部还原（Windows 打包需要全部）；android = 只还原签名密钥。
缺东西时明确报错，让 job 停下而不是产出一个装不上的包。
"""
import base64
import binascii
from pathlib import Path
import os
import sys

ROOT = Path(__file__).resolve().parents[1]
# 与 android/app/build.gradle.kts 里 rootProject.file("../签名密钥/keystore.properties") 对齐：
# gradle 的 rootProject 是 android/，所以这个文件在项目根。
KEY_PROPS = ROOT / '签名密钥/keystore.properties'
KEY_STORE = ROOT / 'ci-release.jks'
TG_API = ROOT / 'pan/internal/provider/telegram/builtin/api.txt'


def require(name):
    value = os.environ.get(name, '')
    if not value.strip():
        raise ValueError(f'缺少 Secret {name}，请在仓库设置里配置后重试')
    return value


def decode_b64(name):
    raw = require(name)
    try:
        data = base64.b64decode(''.join(raw.split()), validate=True)
    except (binascii.Error, ValueError) as exc:
        raise ValueError(f'Secret {name} 不是有效的 base64：{exc}') from exc
    if not data:
        raise ValueError(f'Secret {name} 解码后是空的')
    return data


def android_key():
    KEY_STORE.write_bytes(decode_b64('ANDROID_KEYSTORE_BASE64'))
    KEY_PROPS.write_text(
        'storeFile=ci-release.jks\n'
        f'storePassword={require("ANDROID_STORE_PASSWORD")}\n'
        f'keyAlias={require("ANDROID_KEY_ALIAS")}\n'
        f'keyPassword={require("ANDROID_KEY_PASSWORD")}\n',
        encoding='utf-8',
    )
    print(f'已还原 Android 签名密钥：{KEY_STORE} / {KEY_PROPS}', flush=True)


def telegram_api():
    TG_API.parent.mkdir(parents=True, exist_ok=True)
    TG_API.write_bytes(decode_b64('TG_API_TXT'))
    values = {k.strip().lower(): v.strip() for k, _, v in
              (line.partition('=') for line in TG_API.read_text('utf-8').splitlines())}
    if not values.get('api_id', '').isdigit() or len(values.get('api_hash', '')) != 32:
        raise ValueError('Secret TG_API_TXT 内容不完整（需要 api_id 和 api_hash）')
    print(f'已还原 Telegram api.txt：{TG_API}', flush=True)


def ffmpeg():
    import io
    import zipfile
    data = decode_b64('FFMPEG_ZIP')
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        z.extractall(ROOT / 'ffmpeg')
    print(f'已还原 ffmpeg/：{ROOT / "ffmpeg"}', flush=True)


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else 'all'
    if mode == 'android':
        android_key()
    elif mode == 'windows':
        android_key()
        telegram_api()
        ffmpeg()
    elif mode == 'all':
        android_key()
        telegram_api()
        ffmpeg()
    else:
        raise ValueError(f'未知模式：{mode}（应为 android / windows / 留空）')


if __name__ == '__main__':
    main()
