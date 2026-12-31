'受限令牌构造：打开当前进程令牌，抽出其登录 SID，构建众所周知 SID，并用限制 SID 允许列表调用 CreateRestrictedToken'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类

@数据类
class 已知身份:
    'CreateRestrictedToken 要用的众所周知 SID'
    世界:object
