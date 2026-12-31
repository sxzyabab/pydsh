'宿主操作里的小值处理：内容块文本、工具结果投影、工具全名与目录项映射'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import json
lazy from .值 import 值工具
if 仅类型检查:
    from .工具名 import 工具名别名
    from ...文件系统.文件系统 import 文件元数据,路径元数据,目录子项

__all__=['宿主值工具']


class 宿主值工具:
    '宿主操作里的内容块、工具结果与目录项映射'

    @staticmethod
    def 模组工具名(插件:str,工具:str)->str:
        '模型看见的全名：mcp__插件__工具'
        return 'mcp__'+插件+'__'+工具#MCP 式拼法

    @staticmethod
    def 块文本(内容:object)->str:
        '把内容块里的文本接起来'
        if not isinstance(内容,(list,tuple)):
            return ''
        段=[]
        for 内容块 in 内容:
            if isinstance(内容块,dict) and 内容块.get('type')=='text':
                段.append(内容块['text'] if isinstance(内容块.get('text'),str) else '')
        return ''.join(段)

    @staticmethod
    def 工具调用结果来自(结果:object)->dict:
        '宿主工具结果投影成 tool.call 的 result。失败带 isError'
        文本=宿主值工具.块文本(结果.get('content') if isinstance(结果,dict) else None)
        if isinstance(结果,dict) and 结果.get('isError') is True:
            return {'result':文本,'isError':True}
        return {'result':文本}

    @staticmethod
    def 参数对象(原始:str)->dict:
        '模型的 JSON 参数。解析不了就当空对象'
        try:
            return 值工具.记录(json.loads(原始))
        except Exception:#截断或坏掉
            return {}

    @staticmethod
    def 会话消息列表(消息们:list,别名:工具名别名)->list:
        '只留用户和助手，工具名翻译成模组看见的名字'
        出来=[]
        for 消息 in 消息们:
            if not isinstance(消息,dict) or 消息.get('role') not in ('user','assistant'):
                continue
            内容=消息.get('content') if isinstance(消息.get('content'),(list,tuple)) else []
            调用=[]
            for 内容块 in 内容:
                if isinstance(内容块,dict) and 内容块.get('type')=='tool-call':
                    调用.append({
                        'tool_use_id':内容块.get('id'),
                        'tool':别名.转到模组名(内容块.get('name')),
                        'input':宿主值工具.参数对象(内容块.get('arguments') if isinstance(内容块.get('arguments'),str) else '{}'),
                    })
            出来.append({'role':消息['role'],'text':宿主值工具.块文本(内容),'toolUses':调用})
        return 出来

    @staticmethod
    def 种类名(类型:str)->str:
        '文件种类换成 Claude Code 的词'
        if 类型=='file':
            return 'file'
        if 类型=='directory':
            return 'dir'
        return 'other'

    @staticmethod
    def 尺寸(信息:文件元数据|路径元数据|目录子项|None)->int:
        '没有尺寸时为 0'
        if 信息 is None or 信息.大小 is None:
            return 0
        return 信息.大小

    @staticmethod
    def 读取输出(读取器:object)->str:
        '从已收集的流开头读文本'
        if 读取器 is None:
            return ''
        片=读取器.自偏移读取(0)
        return 片.文本
