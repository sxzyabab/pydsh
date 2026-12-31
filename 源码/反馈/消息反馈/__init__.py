'''同一会话的 put 和 delete 折成还在的助手消息评语，不另开存储。谁调用 put 或 delete，谁等这次追加结束。
'''
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from dataclasses import dataclass as 数据类
lazy from pydantic import BaseModel,ConfigDict,Field
lazy from threading import Lock as 锁类
lazy from uuid import uuid4 as 生成版本
lazy from ...依赖.cordis import 服务
lazy from ...基础设施.通用工具 import utf8字节数
lazy from ...基础设施.通用工具 import 当前毫秒
lazy from ...基础设施.通用工具 import 是否整值数
lazy from ...内核.会话 import 表面查询工具,会话事件
lazy from ..命令_反馈 import 反馈类别表
lazy from .类型 import 消息反馈项,消息反馈评价
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['消息反馈服务','消息反馈项','消息反馈评价','消息反馈配置']

_未写=sentinel('_未写')#可选键没写时的标记，成字典时不带这个键

@数据类(frozen=True)
class 待追加:
    '一次要追加进会话的事件。写出日志时才用 type 与 data'
    种类:str
    数据:dict

@数据类(frozen=True)
class 反馈错误:
    '一次业务拒绝。缺席的键不写进 error'
    错误码:str
    会话标识:object=_未写
    消息标识:object=_未写
    最大字节:object=_未写
    实际字节:object=_未写
    当前:object=_未写

    def 成字典(自身)->dict:
        '调用方按 code 以及当时出现的键读'
        错误={'code':自身.错误码}
        if 自身.会话标识 is not _未写:
            错误['sessionId']=自身.会话标识
        if 自身.消息标识 is not _未写:
            错误['messageId']=自身.消息标识
        if 自身.最大字节 is not _未写:
            错误['maxBytes']=自身.最大字节
        if 自身.实际字节 is not _未写:
            错误['actualBytes']=自身.实际字节
        if 自身.当前 is not _未写:
            错误['current']=自身.当前
        return 错误

@数据类(frozen=True)
class 操作结果:
    'list、put、delete 的返回。离开本包时组回 ok'
    成功:bool
    结果值:object=_未写
    错误:object=_未写

    def 成字典(自身)->dict:
        '调用方按 ok、value、error 读'
        if 自身.成功:
            return {'ok':True,'value':自身.结果值}
        return {'ok':False,'error':自身.错误.成字典()}

class 消息反馈配置(BaseModel):
    '加载器配置。maxNoteBytes 必填，未知键拒绝'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    字节上限:int=Field(alias='maxNoteBytes',ge=1,description='一条评注的 UTF-8 字节上限')

class 消息反馈折叠工具:
    '把同一会话的 put 和 delete 折成现在还在的那些项'

    @staticmethod
    def 当前项(会话标识:str,事件列表:list|tuple)->list:
        '按首次出现的顺序折叠当前反馈。别的会话写在同一份日志里的条目不算'
        反馈项表={}
        for 事件 in 事件列表:
            种类=事件.类型
            数据=事件.数据
            if 种类=='feedback/message-put':
                if type(数据) is not dict or 'sessionId' not in 数据 or 'item' not in 数据:
                    raise ValueError('message-feedback: 已存的 put 不是条目')
                存放项=数据['item']
                if type(存放项) is not dict:
                    raise ValueError('message-feedback: 已存条目不是对象')
                消息标识=存放项['messageId'] if 'messageId' in 存放项 else ''
                评价=存放项['rating'] if 'rating' in 存放项 else None
                版本=存放项['version'] if 'version' in 存放项 else None
                创建毫秒=存放项['createdAt'] if 'createdAt' in 存放项 else None
                更新毫秒=存放项['updatedAt'] if 'updatedAt' in 存放项 else None
                if not isinstance(消息标识,str) or 消息标识=='' or 评价 not in 消息反馈评价:
                    raise ValueError('message-feedback: 已存条目缺 messageId 或 rating')
                if not isinstance(版本,str) or 版本=='':
                    raise ValueError('message-feedback: 已存条目的 version 为空')
                if not 是否整值数(创建毫秒) or 创建毫秒<0 or not 是否整值数(更新毫秒) or 更新毫秒<0 or 更新毫秒<创建毫秒:
                    raise ValueError('message-feedback: 已存条目的时间戳非法')
                评注=存放项['note'] if 'note' in 存放项 else None
                if 评注 is not None and (not isinstance(评注,str) or 评注.strip()==''):
                    raise ValueError('message-feedback: 已存条目的评注是空白')
                类别=存放项['category'] if 'category' in 存放项 else None
                if 类别 is not None and 类别 not in 反馈类别表:
                    raise ValueError('message-feedback: 已存条目的分类不认识')
                反馈项=消息反馈项(消息标识,评价,版本,创建毫秒,更新毫秒,评注,类别)
                if 数据['sessionId']==会话标识:
                    反馈项表[反馈项.消息标识]=反馈项
            elif 种类=='feedback/message-delete':
                if type(数据) is not dict or 'sessionId' not in 数据 or 'messageId' not in 数据:
                    raise ValueError('message-feedback: 已存的 delete 不完整')
                if 数据['sessionId']==会话标识:
                    反馈项表.pop(数据['messageId'],None)
        return list(反馈项表.values())


class 消息反馈服务(服务):
    '按会话串行的消息反馈。拆掉之前不再接收新操作'
    依赖=['sessionPersistence','sessions']
    Config=消息反馈配置
    def __init__(自身,上下文:上下文,配置值:消息反馈配置):
        '以 messageFeedback 名安装，并在纤程拆除时排空在途操作'
        super().__init__(上下文,'messageFeedback')
        自身.评注字节上限=配置值.字节上限
        自身.接纳变更=True
        自身._表锁=锁类()
        自身._会话锁={}
        def 安装排空():
            '拆除时先拒绝新操作，再等每条会话锁放开'
            def 排空():
                with 自身._表锁:
                    自身.接纳变更=False
                    会话锁列表=list(自身._会话锁.values())
                for 一把 in 会话锁列表:
                    一把.acquire()
                    一把.release()
            yield 排空
        上下文.副作用(安装排空,'message-feedback.drain')

    def list(自身,请求:dict)->dict:
        '读当前反馈。持久化明确没有这份会话才返回 session-not-found'
        会话标识=请求['sessionId']
        def 操作()->操作结果:
            def 读出(事件列表:list|tuple,追加:可调用)->操作结果:
                '只读。追加槽留着，是为了和写入走同一个会话入口'
                项列表=[]
                for 反馈项 in 消息反馈折叠工具.当前项(会话标识,事件列表):
                    项列表.append(反馈项.成字典())
                return 操作结果(True,{'items':项列表})
            return 自身._沿会话(会话标识,False,读出)
        return 自身._排队(会话标识,操作).成字典()

    def put(自身,请求:dict)->dict:
        '版本相符才创建或替换。内容没变则不追加事件，版本保持原值'
        评注,错误=自身._解析评注(请求['note'] if 'note' in 请求 else None)
        if 错误 is not None:
            return 错误.成字典()
        会话标识=请求['sessionId']
        消息标识=请求['messageId']
        评价=请求['rating']
        类别=请求['category'] if 'category' in 请求 else None
        期望版本=请求['ifVersion']
        def 操作()->操作结果:
            return 自身._写入(会话标识,消息标识,评价,评注,类别,期望版本)
        return 自身._排队(会话标识,操作).成字典()

    def delete(自身,请求:dict)->dict:
        '版本相符才删除。已经不存在则不追加事件，结果仍是 absent'
        会话标识=请求['sessionId']
        消息标识=请求['messageId']
        期望版本=请求['ifVersion']
        def 操作()->操作结果:
            return 自身._删除(会话标识,消息标识,期望版本)
        return 自身._排队(会话标识,操作).成字典()

    def _解析评注(自身,评注:object)->tuple:
        '没有评注是成功。空白或超出字节上限是业务拒绝，原文不修剪'
        if 评注 is None:
            return None,None
        if not isinstance(评注,str) or 评注.strip()=='':
            return None,操作结果(False,_未写,反馈错误('note-blank'))
        字节数=utf8字节数(评注)
        if 字节数>自身.评注字节上限:
            return None,操作结果(False,_未写,反馈错误('note-too-large',最大字节=自身.评注字节上限,实际字节=字节数))
        return 评注,None

    def _排队(自身,会话标识:str,操作:可调用)->操作结果:
        '同一会话的操作串行。表锁内占住会话锁，避免拆除把正在进入的操作漏掉'
        with 自身._表锁:
            if not 自身.接纳变更:
                raise RuntimeError('message-feedback: 服务正在拆除')
            会话锁=自身._会话锁.get(会话标识)
            if 会话锁 is None:
                会话锁=锁类()
                自身._会话锁[会话标识]=会话锁
            会话锁.acquire()
        try:
            return 操作()
        finally:
            会话锁.release()

    def _沿会话(自身,会话标识:str,要写:bool,操作:可调用)->操作结果:
        '在线会话直接写。不在线才打开持久化句柄'
        #观察之后再读一次在线，刚创建的会话不能当成缺失
        if 自身.ctx.sessions.获取(会话标识) is None and 自身.ctx.sessionPersistence.观察(会话标识) is None and 自身.ctx.sessions.获取(会话标识) is None:
            return 操作结果(False,_未写,反馈错误('session-not-found',会话标识=会话标识))

        #在线会话对账末条已落盘，再把快照交给操作
        在线=自身.ctx.sessions.获取(会话标识)
        if 在线 is not None:
            def 追加在线(变更:待追加|None=None):
                '有变更就追加，然后核对在线头和末条事件已经落盘'
                if 变更 is not None:
                    在线.追加(变更.种类,变更.数据)
                快照=在线.snapshotEvents()
                末条=快照[-1] if len(快照)>0 else None
                if not 自身.ctx.sessions.落盘(在线):
                    raise RuntimeError(f"message-feedback：没有耐久性监听器参与活动会话 '{会话标识}'")
                with 自身.ctx.sessionPersistence.打开(会话标识,'read') as 句柄:
                    末序号=0 if 末条 is None else 末条.序号
                    落盘事件=句柄.读取事件切片(末序号,1)['events']
                    头字段列表=('id','createdAt','cwd')
                    在线三元=tuple(在线.header[头字段] if 头字段 in 在线.header else None for 头字段 in 头字段列表)
                    句柄三元=tuple(句柄.header[头字段] if 头字段 in 句柄.header else None for 头字段 in 头字段列表)
                    if 在线三元!=句柄三元 or (末条 is not None and (len(落盘事件)==0 or 落盘事件[0]!=末条.转字典())):
                        raise RuntimeError(f"message-feedback：活动会话 '{会话标识}' 的反馈前缀不是耐久的")
            return 操作(在线.snapshotEvents(),追加在线)

        #冷会话按要写打开句柄，追加后刷盘再广播
        with 自身.ctx.sessionPersistence.打开(会话标识,'write' if 要写 else 'read') as 句柄:
            事件列表=[会话事件.从原始(记录) for 记录 in 句柄.读取事件切片()['events']]
            def 追加冷(变更:待追加|None=None):
                '没有变更也要刷盘。观察者失败只记日志，不推翻已经写入的反馈'
                条目=None
                if 变更 is not None:
                    条目={'type':变更.种类,'data':变更.数据,'seq':len(事件列表),'time':当前毫秒()}
                    [条目] >> 句柄
                句柄.刷盘()
                if 条目 is None:
                    return
                try:
                    自身.ctx.并发广播('feedback/committed',{
                        'meta':句柄.header,
                        'inheritedEventCount':句柄.inheritedEventCount,
                        'events':[事件.转字典() for 事件 in 事件列表]+[条目],
                    })
                except Exception as 错误:
                    自身.ctx.日志.警告('message-feedback：已提交反馈的观察者失败 '+str(错误))
            return 操作(事件列表,追加冷)

    def _写入(自身,会话标识:str,消息标识:object,评价:object,评注:str|None,类别:object|None,期望版本:object)->操作结果:
        '目标消息不存在、版本不符、或内容相同，都在追加前决定'
        if 评价 not in 消息反馈评价 or not isinstance(消息标识,str) or 消息标识=='':
            raise ValueError('message-feedback: rating 或 messageId 非法')
        if 类别 is not None and 类别 not in 反馈类别表:
            raise ValueError('message-feedback: 分类不认识')
        def 操作(事件列表:list|tuple,追加:可调用)->操作结果:
            原项=None
            for 反馈项 in 消息反馈折叠工具.当前项(会话标识,事件列表):
                if 反馈项.消息标识==消息标识:
                    原项=反馈项
                    break
            有目标=False
            for 事件 in 事件列表:
                if 事件.类型!='assistant/message' or not 表面查询工具.是否追加表面事件(事件):
                    continue
                消息=表面查询工具.事件派生消息(事件)
                if 消息 is not None and 'id' in 消息 and 消息['id']==消息标识:
                    有目标=True
                    break
            if not 有目标:
                return 操作结果(False,_未写,反馈错误('target-not-found',会话标识=会话标识,消息标识=消息标识))
            原版本=None if 原项 is None else 原项.版本
            if 期望版本!=原版本:
                当前=None if 原项 is None else 原项.成字典()
                return 操作结果(False,_未写,反馈错误('version-conflict',当前=当前))
            if 原项 is not None and 原项.评价==评价 and 原项.评注==评注 and 原项.类别==类别:
                追加()
                return 操作结果(True,原项.成字典())
            此刻=当前毫秒()
            创建毫秒=此刻 if 原项 is None else 原项.创建毫秒
            更新毫秒=此刻 if 原项 is None else max(此刻,原项.更新毫秒)
            新项=消息反馈项(消息标识,评价,str(生成版本()),创建毫秒,更新毫秒,评注,类别)
            追加(待追加('feedback/message-put',{'sessionId':会话标识,'item':新项.成字典()}))
            return 操作结果(True,新项.成字典())
        return 自身._沿会话(会话标识,True,操作)

    def _删除(自身,会话标识:str,消息标识:object,期望版本:object)->操作结果:
        '已有条目版本不符就拒绝。没有条目则空追加，表示缺席已经成立'
        def 操作(事件列表:list|tuple,追加:可调用)->操作结果:
            原项=None
            for 反馈项 in 消息反馈折叠工具.当前项(会话标识,事件列表):
                if 反馈项.消息标识==消息标识:
                    原项=反馈项
                    break
            if 原项 is not None:
                if 期望版本!=原项.版本:
                    return 操作结果(False,_未写,反馈错误('version-conflict',当前=原项.成字典()))
                追加(待追加('feedback/message-delete',{'sessionId':会话标识,'messageId':消息标识}))
            else:
                追加()
            return 操作结果(True,{'absent':True})
        return 自身._沿会话(会话标识,True,操作)

默认=消息反馈服务
default=默认
