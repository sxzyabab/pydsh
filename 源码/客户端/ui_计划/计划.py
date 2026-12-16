'从已记录事件里读出计划，以及计划资源地址的解析。这一层不碰页面'
import json
import re
from urllib.parse import unquote as 还原转义#百分号还原

__all__=['已提交计划','解析计划地址']

首行标题正则=re.compile(r'^#\s+(\S[^\r\n]*)')#首行一级标题当计划名
计划地址正则=re.compile(r'^dsh-resource://plan/(?P<路径>[^?#]+)$')#计划资源地址
残缺转义正则=re.compile(r'%(?![0-9A-Fa-f]{2})')#不完整的百分号转义
计划工具名='exit_plan_mode'#上游计划工具的名字
计划事件种类=('tool/call','tool/ptc-dispatch-start','tool/ptc-dispatch')#参数里带计划的事件
子智能体形态={'one-shot','continuable','unknown'}#子智能体地址里合法的运行形态


def 已提交计划(事件):
    '从已记录的 exit_plan_mode 参数读出完整计划。无关或畸形返回 None'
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
    return {'callId':调用标识,'markdown':正文,'title':命中.group(1)}


def 解析计划地址(地址):
    '校验计划资源地址，返回会话地址与调用标识。不支持或转义残缺返回 None'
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
            return {'session':{'kind':'session','sessionId':会话标识},'callId':调用标识}
        case ['subagent',父会话标识,子会话标识,形态,调用标识] if 形态 in 子智能体形态:
            return {
                'session':{
                    'kind':'subagent',
                    'parentSessionId':父会话标识,
                    'childSessionId':子会话标识,
                    'mode':形态,
                },
                'callId':调用标识,
            }
    return None
