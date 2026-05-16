import sys
import os

def get_ipc_address() -> str:
    if sys.platform == "win32":
        return r'\\.\pipe\HexagonalSchedulerPipe'
    else:
        return '/tmp/hexagonal_scheduler.sock'
