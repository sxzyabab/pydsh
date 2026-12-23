'''自动恢复对外的值：启动策略、候选进度、一次运行的报告，以及视图帧。

进程内一律对象。跨线与落盘时再转成 dict，键保持上游原文
'''
from __future__ import annotations
from dataclasses import dataclass as 数据类
from .异常 import 会话自动恢复错误

__all__=[
    '策略表','候选状态表','可报告状态表','恢复候选','恢复报告条目','运行报告','恢复视图',
    '构造候选','构造报告条目','生成初始视图',
]

#启动时对一个被中断会话的处理：恢复并继续、列出来等人决定、直接忘掉
策略表=('resume','ask','off')

#一个候选的进度：等人决定、等恢复空位、正在恢复、恢复结束
候选状态表=('awaiting-decision','queued','resuming','resumed','failed')

#只有这两种算结束，才进这一次运行的报告
可报告状态表=('resumed','failed')

@数据类(frozen=True)
class 恢复候选:
    '一个启动候选。标题、错误缺席时跨线不留这个键'
    会话标识:str
    状态:str
    标题:object=None
    错误:object=None
    错误码:object=None

    def 转字典(自身)->dict:
        '界面与报告仍按线协议键读'
        条目={'sessionId':自身.会话标识,'status':自身.状态}
        if 自身.标题 is not None:
            条目['title']=自身.标题
        if 自身.错误 is not None:
            条目['error']=自身.错误
        if 自身.错误码 is not None:
            条目['errorCode']=自身.错误码
        return 条目

@数据类(frozen=True)
class 恢复报告条目:
    '一次运行里已结束的候选'
    会话标识:str
    状态:str
    标题:object=None
    错误:object=None
    错误码:object=None

    def 转字典(自身)->dict:
        '落盘与界面仍按线协议键读'
        条目={'sessionId':自身.会话标识,'status':自身.状态}
        if 自身.标题 is not None:
            条目['title']=自身.标题
        if 自身.错误 is not None:
            条目['error']=自身.错误
        if 自身.错误码 is not None:
            条目['errorCode']=自身.错误码
        return 条目

    @staticmethod
    def 从原始(条目:dict)->恢复报告条目:
        '存储里的一条报告条目收成对象'
        return 恢复报告条目(
            条目['sessionId'],条目['status'],
            条目['title'] if 'title' in 条目 else None,
            条目['error'] if 'error' in 条目 else None,
            条目['errorCode'] if 'errorCode' in 条目 else None,
        )

@数据类(frozen=True)
class 运行报告:
    '一次已结束运行留下的报告'
    开始时刻:int
    条目:tuple

    @staticmethod
    def 从原始(报告:dict)->运行报告:
        '存储里的一份运行报告收成对象'
        return 运行报告(报告['startedAt'],tuple(恢复报告条目.从原始(项) for 项 in 报告['items']))

@数据类(frozen=True)
class 恢复视图:
    '界面每次读到的整帧'
    前次运行:str
    选择上限:int
    条目:tuple
    较早运行:tuple

    def 转字典(自身)->dict:
        '订阅者仍按线协议键读'
        return {
            'previousRun':自身.前次运行,
            'selectionLimit':自身.选择上限,
            'items':[项.转字典() for 项 in 自身.条目],
            'earlierRuns':list(自身.较早运行),
        }

def 构造候选(会话标识:str,标题:object,状态:str,错误:object=None,错误码:object=None)->恢复候选:
    '一个启动候选。标题缺席时对象上留空'
    if 状态 not in 候选状态表:
        raise 会话自动恢复错误(f'会话自动恢复：候选状态必须是 {候选状态表} 之一，收到的是 {状态!r}')
    return 恢复候选(会话标识,状态,标题,错误,错误码)

def 构造报告条目(候选:恢复候选,状态:str,错误:object,错误码:object)->恢复报告条目:
    '一次运行里已结束的候选。错误与错误码都缺席时对象上留空'
    return 恢复报告条目(候选.会话标识,状态,候选.标题,错误,错误码)

def 生成初始视图(选择上限:int)->恢复视图:
    '构造完成而还没扫描过的视图。前一次运行按已稳定处理，直到存储里读出真值'
    return 恢复视图('settled',选择上限,(),())
