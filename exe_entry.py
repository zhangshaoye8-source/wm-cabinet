"""WM Cabinet 可执行文件入口（带命令行窗口）。"""
import argparse
import json
import sys
import traceback
import webbrowser
from http.server import ThreadingHTTPServer
from pathlib import Path

import server
from appearance import WEB
from oem_store import Registry


def _bundle_root() -> Path:
    if getattr(sys, 'frozen', False):
        return Path(sys._MEIPASS)
    return Path(__file__).resolve().parent


def _exe_dir() -> Path:
    if getattr(sys, 'frozen', False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent


def _ensure_demo_catalog(home: Path, bundle_root: Path) -> None:
    home.mkdir(parents=True, exist_ok=True)
    registry = Registry(home)
    records = json.loads((bundle_root / 'recipes' / 'servo-parts.json').read_text(encoding='utf8'))
    added = 0
    for key, item in records.items():
        if key in registry.entries:
            continue
        files = {
            item[k]: (WEB / 'products' / item[k]).read_bytes()
            for k in ('image', 'faceImage')
            if item.get(k)
        }
        registry._publish(item['order'], item, files)
        added += 1
    checks = registry.root / 'checks'
    checks.mkdir(exist_ok=True)
    path = checks / 'oem-xb5avb1.json'
    if not path.exists():
        with path.open('xb') as f:
            f.write((bundle_root / 'recipes' / 'xb5avb1-check.json').read_bytes())
    if added:
        print(f'已初始化示例器件 {added} 款 -> {home}', flush=True)


def main() -> None:
    if hasattr(sys.stdout, 'reconfigure'):
        try:
            sys.stdout.reconfigure(encoding='utf-8', errors='replace')
            sys.stderr.reconfigure(encoding='utf-8', errors='replace')
        except Exception:
            pass

    exe_dir = _exe_dir()
    bundle_root = _bundle_root()

    parser = argparse.ArgumentParser(description='WM Cabinet 电控柜设计工作台')
    parser.add_argument('--port', type=int, default=8765, help='监听端口（默认 8765）')
    parser.add_argument('--data', type=Path, default=exe_dir / 'workspace', help='工作区目录（默认 EXE 同级 workspace）')
    parser.add_argument('--open', action='store_true', help='启动后自动打开浏览器（默认开启）')
    parser.add_argument('--no-open', action='store_true', help='仅启动服务，不自动打开浏览器')
    args = parser.parse_args()

    _ensure_demo_catalog(args.data, bundle_root)

    http = ThreadingHTTPServer(('127.0.0.1', args.port), server.Handler)
    http.store = server.Storage(args.data)
    addr = f'http://127.0.0.1:{http.server_port}/'
    print('==================================================', flush=True)
    print(f'WM Cabinet 电控柜设计工作台已启动', flush=True)
    print(f'访问地址: {addr}', flush=True)
    print(f'数据目录: {args.data}', flush=True)
    print('按 Ctrl+C 停止服务', flush=True)
    print('==================================================', flush=True)

    if not args.no_open:
        webbrowser.open(addr)

    try:
        http.serve_forever()
    except KeyboardInterrupt:
        print('\n服务已停止。', flush=True)
    finally:
        http.server_close()


if __name__ == '__main__':
    try:
        main()
    except Exception:
        traceback.print_exc()
        if getattr(sys, 'frozen', False):
            input('\n程序发生错误，按回车键退出...')
        sys.exit(1)
