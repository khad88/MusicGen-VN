#!/usr/bin/env python3
"""
Tiện ích khởi chạy máy chủ thử nghiệm cục bộ cho tài liệu Docsify của MusicGen-VN.
Sử dụng:
    python3 docs/serve.py [port]
    hoặc:
    python3 serve.py [port] (nếu chạy từ trong thư mục docs)
"""

import http.server
import os
import socketserver
import sys

DEFAULT_PORT = 3004


def get_docs_dir() -> str:
    script_dir = os.path.dirname(os.path.abspath(__file__))
    if os.path.exists(os.path.join(script_dir, "index.html")):
        return script_dir
    parent_docs = os.path.join(script_dir, "docs")
    if os.path.exists(os.path.join(parent_docs, "index.html")):
        return parent_docs
    return os.getcwd()


def main():
    port = DEFAULT_PORT
    if len(sys.argv) > 1:
        try:
            port = int(sys.argv[1])
        except ValueError:
            print(f"Cổng không hợp lệ: {sys.argv[1]}, sử dụng cổng mặc định {DEFAULT_PORT}")

    docs_dir = get_docs_dir()
    os.chdir(docs_dir)

    handler = http.server.SimpleHTTPRequestHandler
    socketserver.TCPServer.allow_reuse_address = True

    try:
        with socketserver.TCPServer(("", port), handler) as httpd:
            print("\n" + "=" * 65)
            print(f"🎵 Máy chủ Docsify MusicGen-VN đang hoạt động!")
            print(f"🌐 Truy cập tài liệu tại: http://localhost:{port}")
            print(f"📁 Thư mục phục vụ: {docs_dir}")
            print("Nhấn Ctrl + C để dừng máy chủ.")
            print("=" * 65 + "\n")
            httpd.serve_forever()
    except OSError as e:
        if "Address already in use" in str(e):
            alt_port = port + 1
            print(f"Cổng {port} đang bận, đang thử cổng thay thế {alt_port}...")
            sys.argv[1] = str(alt_port)
            main()
        else:
            raise e
    except KeyboardInterrupt:
        print("\nĐã dừng máy chủ Docsify MusicGen-VN.")


if __name__ == "__main__":
    main()
