'从已记录事件里读出计划，以及计划资源地址的解析。这一层不碰页面'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import json
lazy import re
lazy from dataclasses import dataclass as 数据类
lazy from urllib.parse import quote as 网址编码#地址段百分号编码
lazy from urllib.parse import unquote as 还原转义#百分号还原
lazy from ...工具.值 import 解析数据类,字段
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=[
    '计划文档','已提交计划','待审计划',
    '普通会话引用','子智能体会话引用','计划地址',
]

首行标题正则=re.compile(r'^#\s+(\S[^\r\n]*)')#首行一级标题当计划名
计划地址正则=re.compile(r'^dsh-resource://plan/(?P<路径>[^?#]+)$')#计划资源地址
残缺转义正则=re.compile(r'%(?![0-9A-Fa-f]{2})')#不完整的百分号转义
计划工具名='exit_plan_mode'#上游计划工具的名字
计划事件种类=('tool/call','tool/ptc-dispatch-start','tool/ptc-dispatch')#参数里带计划的事件
子智能体形态=('one-shot','continuable','unknown')#子智能体地址里合法的运行形态
地址段安全字符="-_.!~*'()"#与浏览器的 encodeURIComponent 同义


@解析数据类(错误=ValueError)
class 计划文档:
    '一份计划的标题与 Markdown 正文。submitted-plan 节点数据与临时审阅参数共用这两个键，空标题由调用方退回标签原名'
    标题:str=字段(键名='title')
    正文:str=字段(键名='markdown')

    @classmethod
    def 从原始(类,值:dict)->计划文档:
        '把外部计划字典收成文档。标题空值收成空串，其余按旧契约转字符串，多余键不读'
        return 类.解析({
            'title':str(值['title'] or ''),
            'markdown':str(值['markdown']),
        })


@解析数据类(错误=ValueError)
class 已提交计划:
    '一次 exit_plan_mode 提交的计划，按发起它的调用标识认'
    调用标识:str=字段(键名='callId')
    标题:str=字段(键名='title')
    正文:str=字段(键名='markdown')

    @property
    def 文档(自身)->计划文档:
        '提交计划的标题与正文'
        return 计划文档(标题=自身.标题,正文=自身.正文)

    @classmethod
    def 从事件(类,事件:dict)->已提交计划|None:
        '从已记录的调用参数读出完整计划。无关或畸形返回 None'
        if 事件['type'] not in 计划事件种类:
            return None
        数据=事件['data']
        if not isinstance(数据,dict) or 数据.get('name')!=计划工具名:
            return None
        是工具调用=事件['type']=='tool/call'
        调用标识=数据.get('callId') if 是工具调用 else 数据.get('subCallId')
        if not isinstance(调用标识,str) or 调用标识=='':
            return None
        参数=数据.get('arguments')
        if 是工具调用:
            #工具调用里的参数是 JSON 文本，PTC 分发里已经是对象
            if not isinstance(参数,str):
                return None
            try:
                参数=json.loads(参数)
            except ValueError:
                return None
        if not isinstance(参数,dict):
            return None
        正文=参数.get('plan')
        if not isinstance(正文,str):
            return None
        命中=首行标题正则.match(正文.strip())
        if 命中 is None:
            return None
        return 类(调用标识,命中.group(1),正文)

    @classmethod
    def 从原始(类,值:dict)->已提交计划:
        '聊天节点数据里的计划。键名是 submitted-plan 节点的契约，多余键不读'
        return 类.解析({
            'callId':str(值['callId']),
            'title':str(值['title'] or ''),
            'markdown':str(值['markdown']),
        })


@解析数据类(错误=ValueError)
class 待审计划:
    '一张待审计划卡的份额。调用标识缺席表示这次审阅没有对应的已记录调用'
    正文:str=字段(键名='plan')
    调用标识:str|None=字段(键名='callId',默认值=None)

    @classmethod
    def 从原始(类,份额:dict)->待审计划:
        '把提问槽交来的份额收成待审计划。正文缺失时抛 KeyError，多余键不读'
        return 类.解析({
            'callId':份额['callId'] if 'callId' in 份额 else None,
            'plan':份额['plan'],
        })


@解析数据类(错误=ValueError)
class 普通会话引用:
    '普通会话的耐久地址'
    会话标识:str=字段(键名='sessionId')
    种类:str=字段(键名='kind',固定为='session')


@解析数据类(错误=ValueError)
class 子智能体会话引用:
    '子智能体会话的耐久地址。形态是运行形态，取值由地址正则限定'
    父会话标识:str=字段(键名='parentSessionId')
    子会话标识:str=字段(键名='childSessionId')
    形态:str=字段(键名='mode')
    种类:str=字段(键名='kind',固定为='subagent')


@数据类(frozen=True)
class 计划地址:
    '一份计划资源地址：会话引用与发起这次提交的调用标识'
    会话:普通会话引用|子智能体会话引用
    调用标识:str

    @classmethod
    def 自会话(类,上下文:上下文,会话标识:str,调用标识:str)->计划地址:
        '按会话与调用拼地址'
        return 类(类.会话引用(上下文,会话标识),调用标识)

    @staticmethod
    def 会话引用(上下文:上下文,会话标识:str)->普通会话引用|子智能体会话引用:
        '这一会话的耐久引用。子智能体会话要用父子标识'
        子会话=上下文.sessions.subagentAddress(会话标识)
        if 子会话 is None:
            return 普通会话引用(会话标识)
        return 子智能体会话引用(
            父会话标识=子会话['parentSessionId'],
            子会话标识=子会话['childSessionId'],
            形态=子会话['mode'],
        )

    @classmethod
    def 从文本(类,地址:str)->计划地址|None:
        '校验计划资源地址，返回地址对象。不支持或转义残缺返回 None'
        命中=计划地址正则.match(地址)
        if 命中 is None:
            return None
        各段=[]
        for 段 in 命中.group('路径').split('/'):
            if 残缺转义正则.search(段) is not None:
                return None
            各段.append(还原转义(段))
        if '' in 各段:
            return None
        match 各段:
            case [会话标识,调用标识]:
                return 类(普通会话引用(会话标识),调用标识)
            case ['subagent',父会话标识,子会话标识,形态,调用标识] if 形态 in 子智能体形态:
                return 类(子智能体会话引用(父会话标识,子会话标识,形态),调用标识)
        return None

    def 成文本(自身)->str:
        '计划资源地址。各段按 URL 组件规则编码'
        if isinstance(自身.会话,普通会话引用):
            段表=(自身.会话.会话标识,自身.调用标识)
        else:
            段表=(
                'subagent',
                自身.会话.父会话标识,
                自身.会话.子会话标识,
                自身.会话.形态,
                自身.调用标识,
            )
        return 'dsh-resource://plan/'+'/'.join(计划地址.编码段(段) for 段 in 段表)

    @staticmethod
    def 编码段(文本:object)->str:
        '把一段路径按 URL 组件规则编码，与浏览器的 encodeURIComponent 同义'
        return 网址编码(str(文本),safe=地址段安全字符)
