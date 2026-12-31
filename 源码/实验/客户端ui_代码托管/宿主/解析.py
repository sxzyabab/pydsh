'只读 Git 输出的解析，以及识别代码托管平台时的远端顺序'
from __future__ import annotations
lazy import re

__all__=['解析顶层','解析名称','排列基准分支','解析远端','拆分上游分支','排列远端顺序']

顶层行=re.compile(r'\r?\n')
远端行=re.compile(r'^(\S+)\t(.+) \((fetch|push)\)$')


def 解析顶层(输出:str)->str:
    '读 rev-parse 打出的第一行目录。空输出抛错'
    输出段=顶层行.split(输出)
    目录文本=输出段[0] if len(输出段)>0 else ''
    if len(目录文本)==0:
        raise RuntimeError('git rev-parse 没有打出目录')
    return 目录文本


def 解析名称(输出:str)->str|None:
    '读单行名称。没有内容时是 None'
    输出段=顶层行.split(输出)
    名称文本=输出段[0] if len(输出段)>0 else ''
    if len(名称文本)==0:
        return None
    return 名称文本


def 排列基准分支(当前:str|None,输出:str,上限:int)->list:
    '当前分支在前，其余按列出顺序，去重后最多上限个'
    列出=[]
    for 分支名 in 顶层行.split(输出):
        if len(分支名)>0 and 分支名!=当前:
            列出.append(分支名)
    if 当前 is None:
        全部=列出
    else:
        全部=[当前]+列出
    return 全部[:上限]


def 解析远端(输出:str)->list:
    '按 remote -v 把网址归到远端。fetch 网址排在前面'
    网址分组={}
    顺序=[]
    for 输出行 in 顶层行.split(输出):
        匹配=远端行.match(输出行)
        if 匹配 is None:
            continue
        远端名=匹配.group(1)
        网址=匹配.group(2)
        方向=匹配.group(3)
        if len(远端名)==0:
            continue
        if 远端名 not in 网址分组:
            网址分组[远端名]=[]
            顺序.append(远端名)
        网址表=网址分组[远端名]
        if 网址 in 网址表:
            continue
        if 方向=='fetch':
            网址表.insert(0,网址)
        else:
            网址表.append(网址)
    结果=[]
    for 远端名 in 顺序:
        结果.append({'name':远端名,'urls':网址分组[远端名]})
    return 结果


def 拆分上游分支(上游:str|None,远端表:list)->dict|None:
    '上游分支拆成最长匹配的远端和远端上的分支名。对不上则 None'
    if 上游 is None:
        return None
    最长=None
    for 候选 in 远端表:
        if not 上游.startswith(候选['name']+'/'):
            continue
        if 最长 is None or len(候选['name'])>len(最长['name']):
            最长=候选
    if 最长 is None:
        return None
    return {'remote':最长,'branch':上游[len(最长['name'])+1:]}


def 排列远端顺序(上游:str|None,远端表:list)->list:
    '识别代码托管时的顺序：上游所在远端、origin、其余按列出顺序'
    跟踪=拆分上游分支(上游,远端表)
    跟踪远端=None if 跟踪 is None else 跟踪['remote']

    def 计算远端档位(远端:dict)->int:
        '档位越小越先认'
        if 远端 is 跟踪远端:
            return 0
        if 远端['name']=='origin':
            return 1
        return 2

    return sorted(list(远端表),key=计算远端档位)
