'后台终端发送对通用任务拉取源的适配。活发送是操作回调返回的那一次正在进行的发送'
from __future__ import annotations
from collections.abc import Callable as 可调用
from .渲染 import 渲染发送读取
from ...基础设施.通用工具 import utf8字节数

def 作成发送源(操作:可调用)->dict:
    """把后端的消费型发送读取器适配成注册表拉取源。
    操作是零参可调用，返回活发送或 None
    """
    def 读取(起始字节:int)->dict:
        '按已交付字节保持游标单调；发送尚未开始则交空'
        活发送=操作()
        if 活发送 is None:
            return {'text':'','nextOffset':起始字节,'lossy':False}
        文本=渲染发送读取(活发送.读取输出())
        return {'text':文本,'nextOffset':起始字节+utf8字节数(文本),'lossy':False}
    return {'read':读取}

__all__=['作成发送源']
