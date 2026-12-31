'工具结果的归整：无损快照、失败消息与失败结果'
from __future__ import annotations
lazy from ...模型后端.llm import 异常工具, harness错误 as 框架错误
lazy from ...工具.值 import json值工具,解析数据类,字段
lazy from .异常 import 工具错误,工具输出错误
lazy from .执行 import 工具结果

__all__=[
    '错误身份','结果归整工具',
]

@解析数据类(错误=工具错误)
class 错误身份:
    '抛出的框架错误在结果里留下的稳定身份。线上键只在 转字典 里出现'
    名称:str=字段(键名='name',最小长度=1)
    码:str=字段(键名='code',最小长度=1)

    @classmethod
    def 从错误(类,错误:object)->错误身份|None:
        '框架错误取自己的 name 与 code；其余抛出值没有身份，给 None'
        if isinstance(错误,框架错误):
            return 类(错误.name,错误.code)
        return None

class 结果归整工具:
    '围绕一次工具派发结局的纯操作：读消息、快照值与生成失败结果'
    @staticmethod
    def 错误消息(错误:object)->str:
        '从任意抛出值取一段人类可读消息。Python 异常没有 message 属性，dict 那条是跨线的错误对象'
        if isinstance(错误,dict) and isinstance(错误.get('message'),str):
            return 错误['message']
        return str(错误)

    @staticmethod
    def 错误描述(错误:object)->str:
        '工具失败消息：框架错误与跨线错误对象保持原文，其余异常补类名、系统错误号与失败阶段'
        if isinstance(错误,框架错误):
            return 结果归整工具.错误消息(错误)
        return 异常工具.失败摘要(错误)

    @staticmethod
    def 从内容取失败消息(内容:object)->str:
        '从策略反馈导出一条失败消息，不改其已渲染块'
        文本列表=[]
        for 内容块 in 内容:
            if 内容块['type']=='text':
                文本列表.append(内容块['text'] if 'text' in 内容块 else '')
            else:
                文本列表.append(f'[{内容块["type"]} content]')
        文本='\n'.join(文本列表)
        return 文本 if len(文本)>0 else '工具结果被执行后策略拦截'

    @staticmethod
    def 投影失败(工具名:str,投影器:str,错误:object)->工具输出错误:
        '把一次投影器异常转成规范的非法输出失败'
        return 工具输出错误(工具名,['output.'+投影器+' 失败: '+结果归整工具.错误描述(错误)])

    @staticmethod
    def 快照投影(工具名:str,投影器:str,候选:object)->object:
        '在后续耐久结果物化之前快照一次投影器结果'
        try:
            return json值工具.快照json值(候选)
        except ValueError:
            raise 工具输出错误(工具名,['output.'+投影器+' 返回了非无损 JSON'])

    @staticmethod
    def 快照工具值(工具名:str,候选:object)->object:
        '把一次函数体或策略值快照进规范非法输出失败类'
        try:
            return json值工具.快照json值(候选)
        except ValueError:
            raise 工具输出错误(工具名,['value 不是无损 JSON'])

    @staticmethod
    def 工具错误结果(错误:object)->工具结果:
        '任意抛出值转成失败结果对象'
        身份=错误身份.从错误(错误)
        消息=结果归整工具.错误描述(错误)
        失败={'message':消息}
        if 身份 is not None:
            失败['info']=身份.转字典()
        return 工具结果(内容=[{'type':'text','text':'错误: '+消息}],是否错误=True,错误=失败)
