'LSP 基础协议成帧：字节流上按 Content-Length 分隔的 JSON-RPC'
from __future__ import annotations
import json
from ..语言服务器 import 语言服务器协议错误
from .内容长度帧 import 编码内容长度帧,内容长度帧解码器
from .异常 import 帧协议错误
from ...基础设施.通用工具 import 紧凑json编码,重载运算符

头段上限字节=1<<16#头段最多 65536 字节

def 编码消息(消息:object)->bytes:
    '把一条 JSON-RPC 消息编码成成帧的 LSP 缓冲（Content-Length: N\\r\\n\\r\\n<utf-8 json>）'
    正文=紧凑json编码(消息).encode('utf-8')
    return 编码内容长度帧(正文)

class 消息解码器:
    """Content-Length 成帧 JSON-RPC 的流式解码器。
    喂入 stdout 分块；返回此刻已完整的消息体。
    只解析 Content-Length 头，忽略其他头（例如 Content-Type），与基础协议一致
    """
    def __init__(自身,最大消息字节:int):
        '记下单条成帧正文上限'
        自身._解码器=内容长度帧解码器(最大消息字节,头段上限字节)

    @重载运算符('<<')
    def 推入(自身,输入块:object)->list:
        '追加一块数据，并返回此刻已完整的每一条消息体'
        if isinstance(输入块,str):
            输入块=输入块.encode('utf-8')
        elif isinstance(输入块,(bytes,bytearray)) is False:#memoryview 等缓冲
            输入块=bytes(输入块)
        try:
            正文列表=自身._解码器 << 输入块
        except 帧协议错误 as 错误:#帧失败统一用 LSP_PROTOCOL
            raise 语言服务器协议错误(str(错误))
        消息列表=[]
        for 正文 in 正文列表:
            try:
                消息列表.append(json.loads(正文.decode('utf-8')))
            except json.JSONDecodeError as 错误:
                raise 语言服务器协议错误(f'语言服务器消息正文不是合法 JSON：{错误}')
        return 消息列表
