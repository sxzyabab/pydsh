'系统提示与运行时上下文两条表面投影：决定消息怎么到达表面，但不拥有提交'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ...模型后端.llm import 消息工具
lazy from ..会话 import 表面查询工具
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ..会话 import 会话,会话事件

__all__=('系统节点','保留快照','消息读取工具','系统提示投影','运行时上下文投影')

系统提示种类='system-prompt'
运行时上下文种类='runtime-context'
清空文案='<system-reminder>\n当前运行时上下文：无。更早的运行时上下文快照不再适用。\n</system-reminder>'

class 消息读取工具:
    '读取持久消息来源与单文本内容的纯操作'

    @staticmethod
    def 是否本源(消息:dict)->bool:
        '消息是否由本投影插件拥有'
        来源=消息['source'] if 'source' in 消息 else None
        if 来源 is None:
            return False
        return 'kind' in 来源 and 来源['kind']==运行时上下文种类

    @staticmethod
    def 获取文本(消息:dict)->str|None:
        '取出单文本块消息的文本；否则缺省。空内容视为空串'
        内容=消息['content'] if 'content' in 消息 and 消息['content'] is not None else []
        if len(内容)==0:
            return ''
        if len(内容)!=1:
            return None
        内容块=内容[0]
        if 内容块['type']!='text':
            return None
        return 内容块['text']

@数据类(frozen=True)
class 系统节点:
    '系统提示表面上仍存活的一个消息节点及其文本'
    序号:int
    文本:str|None

    @classmethod
    def 从消息(类,序号:int,消息:dict)->系统节点:
        '从持久消息值构造节点快照，空内容按空串'
        内容=消息['content']
        文本='' if len(内容)==0 else 消息读取工具.获取文本(消息)
        return 类(序号,文本)

    def 文本为空(自身)->bool:
        '节点文本是否为空串'
        return 自身.文本==''

    def 是否同文(自身,文本:str)->bool:
        '节点文本是否与给定文本相同'
        return 自身.文本==文本

@数据类(frozen=True)
class 保留快照:
    '最近保留在表面上的运行时上下文快照身份与文本'
    序号:int
    文本:str|None

    @classmethod
    def 从消息(类,序号:int,消息:dict)->保留快照:
        '从持久消息值构造保留快照'
        return 类(序号,消息读取工具.获取文本(消息))

    def 是否同文(自身,文本:str)->bool:
        '保留快照的文本是否与给定文本相同'
        return 自身.文本==文本

class 系统提示投影:
    '决定已渲染系统提示如何到达表面，但不拥有提交'
    def __init__(自身,会话:会话):
        '持有目标会话'
        自身.会话=会话

    @staticmethod
    def 创建系统消息(文本:str,section列表:list|None=None)->dict:
        '创建并冻结一条已标识系统角色消息；空串表示无系统提示'
        return 消息工具.创建消息({
            'role':'system',
            'content':[] if len(文本)==0 else [{'type':'text','text':文本}],#空串不放文本块
            'source':{'kind':系统提示种类,'sections':[] if section列表 is None else section列表},
        })

    def _系统节点(自身)->tuple:
        '按表面顺序仍存活的 system/message 节点'
        节点列表=[]
        事件列表=自身.会话.events
        for 序号 in 自身.会话.surface.nodes:
            事件=事件列表[序号]
            if 事件 is None or 事件.类型!='system/message':
                continue
            节点列表.append(系统节点.从消息(序号,事件.数据['message']))
        return tuple(节点列表)

    def _替换(自身,序号:int,文本:str)->dict:
        '替换单节点的未提交项'
        return {
            'message':系统提示投影.创建系统消息(文本),
            'intent':{'surfaceOp':{'op':'replace','startSeq':序号,'endSeq':序号},'sourceEventSeqs':[序号]},
        }

    def 投影(自身,渲染文本:str,输入:dict)->list:
        '按准备好的路由与系列调和有效文本与保留节点'
        节点列表=自身._系统节点()
        if len(节点列表)==0:
            return [{'message':系统提示投影.创建系统消息(渲染文本),'intent':{'surfaceOp':'append'}}]
        首节点=节点列表[0]
        最近非空=首节点
        for 节点 in reversed(节点列表):
            if not 节点.文本为空():
                最近非空=节点
                break
        历史内=输入['inHistory'] if 'inHistory' in 输入 else False
        开新系列=输入['startsSeries'] if 'startsSeries' in 输入 else False
        if (not 历史内) or 开新系列 or len(渲染文本)==0:#不在历史内、新系列或空文本时，把头改成渲染结果并清空后面的节点
            更新=[]
            for 节点 in 节点列表[1:]:
                if not 节点.文本为空():
                    更新.append(自身._替换(节点.序号,''))
            if not 首节点.是否同文(渲染文本):
                更新.append(自身._替换(首节点.序号,渲染文本))
            return 更新
        if 最近非空.是否同文(渲染文本):
            return []
        return [{'message':系统提示投影.创建系统消息(渲染文本),'intent':{'surfaceOp':'append'}}]#历史内且文本变了才追加

class 运行时上下文投影:
    '跟踪上次保留的运行时上下文快照，但不拥有其提交'
    def __init__(自身,上下文:上下文,会话:会话):
        '先一次性恢复投影状态，再跟随权威会话事件'
        自身.保留=None#尚未扫描；见过后 None 表示扫描过但没留下
        自身._已见本源=False
        表面=set(会话.surface.nodes)
        for 事件 in reversed(会话.events):
            if 事件.类型!='user/message' or not 消息读取工具.是否本源(事件.数据):
                continue
            if not 自身._已见本源:
                自身._已见本源=True
            if 事件.序号 in 表面:
                自身.保留=保留快照.从消息(事件.序号,事件.数据)
                break#倒序下第一个仍在表面上的就是最近保留
        def 跟随(派发对象:object,主题:object,事件:会话事件):
            '跟随本会话事件'
            if 主题 is not 会话:
                return
            if 事件.类型=='user/message' and 消息读取工具.是否本源(事件.数据):
                自身.保留=保留快照.从消息(事件.序号,事件.数据)
                自身._已见本源=True
            elif 自身.保留 is not None and 表面查询工具.是否替换表面事件(事件):
                来源序号=事件.来源
                if 来源序号 is not None and 自身.保留.序号 in 来源序号:
                    自身.保留=None
        上下文.监听('session/event',跟随)

    def 投影(自身,当前:str,段落列表:list)->dict|None:
        '仅当保留值与当前渲染不同时才创建未提交快照'
        从未有过=not 自身._已见本源 and 自身.保留 is None
        if 从未有过 and len(当前)==0:
            return None
        快照=清空文案 if len(当前)==0 else 当前#空渲染写成清空标记，避免表面留下旧快照
        if 自身.保留 is not None and 自身.保留.是否同文(快照):
            return None
        if len(段落列表)==0:
            来源={'kind':运行时上下文种类,'form':'snapshot','sections':[]}
        else:
            来源={'kind':运行时上下文种类,'form':'snapshot','sections':段落列表}
        return 消息工具.创建用户消息({
            'content':[{'type':'text','text':快照}],
            'source':来源,
        })
