'变更视图的资源地址和页签类型'
from __future__ import annotations
from urllib.parse import quote,unquote
import re

__all__=['变更种类','变更标识','生成变更地址','解析变更地址','生成变更页标题','生成变更定义','读取编号']

变更种类='forge-changes'
变更标识='@deepseek-ai/dsh-experimental-client-ui-forge/changes'
前缀='dsh-resource://forge-changes/'
编号模式=re.compile(r'/(\d+)/?(?:[?#].*)?$')


def 读取编号(条目:dict)->int|None:
    '提供方引用上的编号。没有就从网址末尾读'
    引用=条目.get('ref')
    if isinstance(引用,dict) and isinstance(引用.get('number'),int):
        return 引用['number']
    匹配=编号模式.search(条目.get('url') or '')
    if 匹配 is None:
        return None
    数字=匹配.group(1)
    try:
        编号=int(数字)
    except ValueError:
        return None
    return 编号


def 生成变更地址(目标:dict)->str:
    '本地或某一个变更请求的地址'
    会话前缀=前缀+quote(str(目标['sessionId']),safe='')+'/'
    来源=目标['source']
    if 来源['kind']=='local':
        return 会话前缀+'local'
    return 会话前缀+'change/'+quote(来源['url'],safe='')


def 解析变更地址(地址:object)->dict|None:
    '读回会话和来源。不是这个包生成的地址则 None'
    if not isinstance(地址,str) or not 地址.startswith(前缀):
        return None
    地址段=地址[len(前缀):].split('/')
    if len(地址段)<2 or len(地址段)>3:
        return None
    会话段=地址段[0]
    种类=地址段[1]
    网址段=地址段[2] if len(地址段)==3 else None
    if 会话段=='' or (len(地址段)==3 and 种类!='change'):
        return None
    try:
        会话标识=unquote(会话段)
        if 种类=='local' and 网址段 is None:
            return {'sessionId':会话标识,'source':{'kind':'local'}}
        if 种类=='change' and 网址段:
            return {'sessionId':会话标识,'source':{'kind':'change','url':unquote(网址段)}}
    except ValueError:
        return None
    return None


def 生成变更页标题(来源:dict)->str:
    '本地变更，或带编号的变更'
    if 来源['kind']=='local':
        return '本地变更'
    编号=读取编号({'ref':None,'url':来源['url']})
    if 编号 is None:
        return '变更'
    return '#'+str(编号)+' 的变更'


def 生成变更定义()->dict:
    '右侧栏变更页签类型。访问过的正文保持挂载'
    def 能打开(地址:object)->bool:
        '地址能解析才打开'
        return 解析变更地址(地址) is not None

    def 读取地址标题(地址:object)->str:
        '按地址取标题'
        目标=解析变更地址(地址)
        if 目标 is None:
            return 地址
        return 生成变更页标题(目标['source'])

    return {
        'id':变更标识,
        'kind':变更种类,
        'keepMounted':True,
        'patterns':[前缀+'**'],
        'canOpen':能打开,
        'title':读取地址标题,
    }
