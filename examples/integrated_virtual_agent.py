#!/usr/bin/env python3
"""
默认交互运行入口

@LEGACY @WRAPPER
此文件已废弃，仅作为兼容 wrapper 保留。

推荐用法：
    python -m apps.cli.main
    或
    python apps/cli/main.py
"""

from apps.cli.main import main

if __name__ == "__main__":
    main()
