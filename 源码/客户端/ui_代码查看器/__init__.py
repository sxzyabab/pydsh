'''只读代码查看器：提供 code.viewer 组件工厂。

带行号、可选自动换行、增量追加、文件内查找与复制。任何界面插件都能渲染它，
不必自己引入代码高亮。'''
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from dataclasses import dataclass as 数据类
lazy from ...工具.代码语言 import 按路径解析语言
lazy from .查找 import 查找状态, 查找选项, 查找工具
lazy from .词典 import 词典
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=[
    '代码查看器插件','代码查看器输入','代码查看器工厂','查看器句柄',
    '查找状态','查找选项','词典','工厂名',
]

工厂名='code.viewer'#根作用域的可复用组件工厂名


@数据类(frozen=True)
class 代码查看器输入:
    '''一次查看器渲染的输入。

    code 是源码文本；path 用于推断语言；wrap 为真时自动换行；
    partial 为真时提示查找只覆盖已加载内容。'''
    源码:str
    路径:str|None=None
    换行:bool=False
    局部:bool=False

    @classmethod
    def 从原始(类,原始:dict)->代码查看器输入:
        '从调用方交来的字典收成只读值'
        if not isinstance(原始,dict):
            raise TypeError('代码查看器输入必须是对象')
        return 类(
            原始['code'],
            原始.get('path'),
            bool(原始.get('wrap',False)),
            bool(原始.get('partial',False)),
        )

    def 语言(自身)->str:
        '按路径推断语言；没有路径就是纯文本'
        if 自身.路径 is None:
            return 'text'
        语言=按路径解析语言(自身.路径)
        return 'text' if 语言 is None else 语言


@数据类
class 查看器句柄:
    '''已挂载的查看器。

    正文可以增量追加；查找与复制读的是完整源码，不只是视口内的行。'''
    def __init__(自身,输入:代码查看器输入,挂载:可调用,卸载:可调用):
        '记下输入与两个生命周期回调'
        自身.输入=输入
        自身._挂载=挂载
        自身._卸载=卸载
        自身.已卸载=False
        自身.查找=查找状态()

    def 追加(自身,更多源码:str):
        '增量前缀更新：直接追加行，不重置查找查询、选区或滚动位置'
        if 自身.已卸载:
            return
        自身.输入=代码查看器输入(
            自身.输入.源码+更多源码,自身.输入.路径,自身.输入.换行,自身.输入.局部,
        )
        自身._挂载(自身.输入)

    def 复制文本(自身)->str:
        '复制当前完整源码，不带行号'
        return 自身.输入.源码

    def 设置查找(自身,查询:str,选项:查找选项=None)->dict:
        '重算匹配并交回计数'
        自身.查找=查找工具.计算匹配(自身.输入.源码,查询,选项)
        return {'count':自身.查找.总数,'capped':自身.查找.已截断}

    def 卸载(自身):
        '卸载后不再渲染。幂等'
        if 自身.已卸载:
            return
        自身.已卸载=True
        自身._卸载()


class 代码查看器工厂:
    '根作用域的 code.viewer 工厂。渲染时把描述交给槽位'

    def __init__(自身,上下文:上下文):
        '记下上下文与已挂载的查看器'
        自身.ctx=上下文
        自身._已挂载={}
        自身.词典=词典()
        自身._拆除=上下文.slots.登记工厂(
            {'name':工厂名,'scope':'root'},自身,
        )
    def 生成界面描述(自身,输入:dict)->dict:
        '把一次渲染输入译成槽位描述。纯函数，0 次远程调用'
        归一=代码查看器输入.从原始(输入)
        return {
            'code':归一.源码,
            'language':归一.语言(),
            'wrap':归一.换行,
            'partial':归一.局部,
        }

    def 渲染(自身,键:str,输入:dict|代码查看器输入)->查看器句柄:
        '登记一个查看器实例，交回可增量追加的句柄'
        归一=输入 if isinstance(输入,代码查看器输入) else 代码查看器输入.从原始(输入)
        def 挂载(当前:代码查看器输入):
            '记下最新描述；槽位渲染器按它取'
            自身._已挂载[键]=自身.生成界面描述({
                'code':当前.源码,'path':当前.路径,
                'wrap':当前.换行,'partial':当前.局部,
            })
        def 卸载():
            '摘掉这一实例'
            自身._已挂载.pop(键,None)
        句柄=查看器句柄(归一,挂载,卸载)
        挂载(归一)
        return 句柄

    def 描述于(自身,键:str)->dict|None:
        '取某个实例当前的描述'
        return 自身._已挂载.get(键)


class 代码查看器插件:
    '登记 code.viewer 工厂'
    依赖=['slots']

    def __init__(自身,上下文:上下文):
        '记下上下文'
        自身.上下文=上下文

    def 初始化(自身):
        '登记工厂'
        自身.工厂=代码查看器工厂(自身.上下文)


default=代码查看器插件
