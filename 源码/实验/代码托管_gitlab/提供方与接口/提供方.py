'GitLab 提供方：把读取与写入角色合成注册表要的提供方 dict'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import json,threading
lazy from ...代码托管 import 托管失败,托管不可用,托管被拒
lazy from ..读取.差异 import 差异工具
lazy from .接口 import gitlab接口
lazy from .提供方读取 import 提供方读取
lazy from .提供方写入 import 提供方写入
if 仅类型检查:
    from ..配置 import gitlab限额

__all__=['gitlab提供方']

class gitlab提供方(提供方读取,提供方写入):
    '通过 glab 读写 GitLab.com 与自建 GitLab 的合并请求'
    def __init__(自身,运行:可调用,宿主列表:tuple,限额:gitlab限额):
        自身.接口=gitlab接口(运行)
        自身.宿主=list({宿主.lower() for 宿主 in 宿主列表})
        自身.已服务=set(自身.宿主)
        自身.限额=限额
        自身.关闭缓存={}
        自身.版本缓存={}
        自身.填充中={}
        自身.版本字节=0
        自身.锁=threading.Lock()

    def 可写(自身,引用:dict,头提交:object)->托管失败|None:
        失败=自身.宿主失败(引用['repository']['host'])
        if 失败 is not None:
            return 托管被拒(失败.消息)
        if 头提交 is not None and not 差异工具.是提交(头提交):
            raise RuntimeError('forge-gitlab：head 提交无效 '+json.dumps(头提交,ensure_ascii=False))
        return None

    def 宿主失败(自身,宿主:str)->托管失败|None:
        if 宿主.lower() in 自身.已服务:
            return None
        return 托管不可用('forge-gitlab 不服务 '+宿主+'；请把它加到提供方的 hosts 设置里')
