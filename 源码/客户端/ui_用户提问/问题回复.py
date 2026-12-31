'迟到的提问回复：把 user-question-reply 收成问题和答案'
from __future__ import annotations
lazy import json
lazy from dataclasses import dataclass
lazy from .异常 import 用户提问错误
lazy from .约定.槽位 import 提问选项,提问问题,提问答案

__all__=['问题回复定义','回复答案值','回复数据','读回复问题','回复种类']

回复种类='user-question-reply'#线协议来源种类


@dataclass(frozen=True)
class 回复数据:
    '''一条迟到回复要显示的全部东西。
    文本 是模型看到的原文，问题读不懂时只显示它；
    时刻 是事件时间的毫秒时间戳；
    读不懂的题与答案在读取时已经跳过，这里只留可显示的。'''
    调用标识:str
    结果:str
    文本:str
    时刻:int
    问题:tuple
    答案:tuple


def 字(值:object)->str|None:
    '只认字符串。别的一律当没有'
    if type(值) is str:
        return 值
    return None


def 读回复问题(值:object)->提问问题|None:
    '''回复正文里的一道题。读不懂就返回 None，这一题不显示。
    只认 dict；id 与 question 都必须是字符串，缺一个就整题跳过。
    选项里缺标签的项丢掉；header 与 detail 不是字符串时当没有。'''
    if type(值) is not dict:
        return None
    编号=字(值.get('id'))
    题干=字(值.get('question'))
    if 编号 is None or 题干 is None:
        return None
    选项=[]
    if type(值.get('options')) is list:
        for 项 in 值['options']:
            if type(项) is not dict:
                continue
            标签=字(项.get('label'))
            if 标签 is None:
                continue
            说明=字(项.get('description'))
            选项.append(提问选项(标签=标签,说明=说明))
    return 提问问题(
        编号=编号,
        题干=题干,
        眉题=字(值.get('header')),
        细节=字(值.get('detail')),
        选项=tuple(选项),
    )


def 读回复答案(值:object)->提问答案|None:
    '''回复正文里的一条答案。读不懂就返回 None，这一条不显示。
    只认 dict；id 必须是字符串、selected 必须是列表，缺一个就整条跳过。
    选择里不是字符串的项丢掉；custom 不是字符串时按没有。'''
    if type(值) is not dict:
        return None
    编号=字(值.get('id'))
    if 编号 is None or type(值.get('selected')) is not list:
        return None
    选择=[]
    for 项 in 值['selected']:
        if type(项) is str:
            选择.append(项)
    自定义=''
    if type(值.get('custom')) is str:
        自定义=值['custom']
    return 提问答案(编号=编号,选择=tuple(选择),自定义=自定义)


def 读回复来源(事件:dict)->dict|None:
    '持久消息上的提问回复来源。对不上则没有'
    数据=事件['data']
    来源=数据.get('source')
    if type(来源) is not dict:
        return None
    if 来源.get('kind')!=回复种类:
        return None
    if type(来源.get('callId')) is not str:
        return None
    if 来源.get('outcome')!='answered':
        return None
    return 来源


def 回复答案值(数据:回复数据,编号:str)->list:
    '一道题的展示顺序：先是选中的标签，再是非空白的自定义'
    答案=None#这一题
    for 项 in 数据.答案:
        if 项.编号==编号:
            答案=项
            break
    if 答案 is None:
        return []
    选中=list(答案.选择)
    自定义=答案.自定义.strip()
    if 自定义=='':
        return 选中
    return 选中+[自定义]


def 匹配(事件:dict)->dict|None:
    '只认追加进来的用户消息，而且来源必须是提问回复'
    if 事件['type']!='user/message' or 事件.get('surfaceOp')!='append':
        return None
    if 读回复来源(事件) is None:
        return None
    return {'id':str(事件['data']['id']),'role':'start','exclusive':True}#独占这条消息


def 模型文本(事件:dict)->str:
    '用户消息里第一段文本。没有就是空串'
    数据=事件['data']
    内容=数据.get('content')
    if type(内容) is not list:
        return ''
    for 项 in 内容:
        if type(项) is dict and 项.get('type')=='text':
            if type(项.get('text')) is str:
                return 项['text']
            return ''
    return ''


def 起始(_上下文:dict,匹配结果:dict,*其余:object)->dict:
    '开节点必须是带回复来源的用户消息。正文不是 JSON 时问题和答案留空'
    事件=匹配结果['event']
    if 事件['type']!='user/message':
        raise 用户提问错误('user-question-reply start requires user/message')
    来源=读回复来源(事件)
    if 来源 is None:
        raise 用户提问错误('user-question-reply start requires a reply source')
    文本=模型文本(事件)
    值=None#解析结果
    try:
        值=json.loads(文本)
    except (ValueError,TypeError):
        #正文是模型看到的原文，不是每条都带问题清单；读不懂就只显示原文
        值=None
    问题表=[]
    答案表=[]
    if type(值) is dict:
        if type(值.get('questions')) is list:
            for 项 in 值['questions']:
                问题=读回复问题(项)
                if 问题 is not None:
                    问题表.append(问题)
        if type(值.get('answers')) is list:
            for 项 in 值['answers']:
                答案=读回复答案(项)
                if 答案 is not None:
                    答案表.append(答案)
    return {
        'seq':事件['seq'],
        'time':事件['time'],
        'data':回复数据(
            调用标识=来源['callId'],
            结果=来源['outcome'],
            文本=文本,
            时刻=事件['time'],
            问题=tuple(问题表),
            答案=tuple(答案表),
        ),
    }


def 更新(上下文:dict,*其余:object)->object:
    '迟到回复没有后续更新'
    return 上下文['state']


def 建视图(上下文:dict)->dict|None:
    '交给聊天节点的可见数据。还没开出来则没有'
    状态=上下文['state']
    if 状态 is None:
        return None
    位置={'kind':'unresolved'}#还没有位置
    起始匹配=上下文['start']
    if 起始匹配 is not None and 起始匹配['location'] is not None:
        位置=起始匹配['location']
    return {
        'key':上下文['key'],
        'kind':'question-reply',
        'id':上下文['id'],
        'target':'chat',
        'anchorSeq':状态['seq'],
        'location':位置,
        'visibility':'visible',
        'data':状态['data'],
    }


问题回复定义={
    'kind':'user-question-reply',#业务种类
    'target':'chat',#聊天目标
    'match':匹配,#认领消息
    'start':起始,#开节点
    'update':更新,#不改状态
    'buildViewNode':建视图,#视图
}
