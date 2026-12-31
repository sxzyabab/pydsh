'SSE 分帧；JSON 错误仍是提供方失败'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy import json
lazy from ...llm import 语言模型错误
lazy from ..模型与定价.回放 import 回放工具
lazy from .传输 import 提供方错误工具

__all__=['事件流解析器']

class 事件流解析器:
    '把响应正文的 SSE 行流解成提供方事件'
    @staticmethod
    def 解析(响应:object,活动:可调用):
        '解码完整 SSE 帧，未终止尾不当成事件'
        数据行=[]
        事件类型=None
        for 原始 in 响应.iter_lines(decode_unicode=True):
            活动()
            if 原始 is None:
                continue
            事件行=原始
            #冒号开头是注释行，空行才结束一帧
            if 事件行.startswith(':'):
                活动()
                continue
            if 事件行=='':
                #空行把已积累的 data 解成一个事件，类型必须和 event 行一致
                if len(数据行)>0:
                    try:
                        原始对象=json.loads('\n'.join(数据行))
                    except Exception:
                        raise 语言模型错误('DeepSeek 消息 SSE 含有非法 JSON','MALFORMED_RESPONSE')
                    事件=回放工具.对象(原始对象)
                    类型=事件.get('type')
                    if not isinstance(类型,str) or (事件类型 is not None and 事件类型!=类型):
                        raise 语言模型错误('DeepSeek 消息 SSE 事件类型不匹配','MALFORMED_RESPONSE')
                    if 类型=='error':
                        raise 提供方错误工具.分类(事件,None)
                    yield 事件
                数据行=[]
                事件类型=None
                continue
            #event 行记类型，data 行去掉前缀后入队
            if 事件行.startswith('event:'):
                事件类型=事件行[6:].lstrip()
            elif 事件行.startswith('data:'):
                数据行.append(事件行[5:].lstrip())
        #流结束时还有没遇到空行的 data，按未终止尾拒绝
        if len(数据行)>0:
            raise 语言模型错误('DeepSeek 消息 SSE 含有非法 JSON','MALFORMED_RESPONSE')
