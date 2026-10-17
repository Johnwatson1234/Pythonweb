"""pytest 公共配置

让测试文件可以直接 `from utils import ...`（指向 network/utils.py）
而不用把 network 做成一个正式的包。
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "network"))
