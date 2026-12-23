'''Team 状态从已提交的会话事件增量折叠，并给出只含耐久事实的客户端视图。

投影只保留任务板、保存的开关与恢复元数据；历史名册与邮箱记录保持可读，但不重建状态机'''
from __future__ import annotations
from collections.abc import Callable as 可调用
from typing import TYPE_CHECKING as 仅类型检查
import re
from ..支撑.类型 import 团队标识,团队任务标识
from ..任务.任务图 import 断言任务图候选
from ..任务.任务 import 团队任务
from ..异常 import 团队状态损坏,错误文案
from ....会话.会话投影 import 投影定义
from ..任务.任务视图 import 投影任务视图
if 仅类型检查:
    from ....内核.会话 import 会话事件

__all__=[
    '空团队状态','团队投影定义','团队投影视图',
]

数字任务标识模式=re.compile(r'^task-([0-9]+)\Z')

def 空团队状态(根标识:str,继承事件数:int=0)->dict:
    '''为一个 Team 身份构造空状态。

    继承事件数之前的 team/mode 属于被继承的前缀，不改变新根的开关'''
    return {
        'inheritedEventCount':继承事件数,
        'id':团队标识(根标识),
        'tasks':[],
        'nextTaskNumber':1,
    }

def 校验会话标识(值:object)->str:
    '非空字符串的会话身份'
    if not isinstance(值,str) or len(值)<1:
        raise 团队状态损坏('会话标识非法')
    return 值

def 校验团队标识(值:object)->str:
    '非空字符串的 Team 身份'
    return 团队标识(校验会话标识(值))

def 校验任务标识(值:object)->str:
    '任务 id；非空字符串'
    if not isinstance(值,str) or len(值)<1:
        raise 团队状态损坏('任务标识非法')
    return 团队任务标识(值)

def 校验任务快照(快照:object)->dict:
    '''校验一条持久化任务快照。

    ownerName 只在 ownerId 同时存在时合法：恢复时不得凭空造出所有者名'''
    #修订、标题、详情先过类型
    if not isinstance(快照,dict):
        raise 团队状态损坏('任务快照缺失')
    修订=快照.get('revision')
    if isinstance(修订,bool) or not isinstance(修订,int) or 修订<=0:
        raise 团队状态损坏('任务修订非法')
    if not isinstance(快照.get('subject'),str) or not isinstance(快照.get('description'),str):
        raise 团队状态损坏('任务标题与详情必须是字符串')
    #blockedBy 与 writeScopes 只能是字符串数组
    for 键 in ('blockedBy','writeScopes'):
        if not isinstance(快照.get(键,[]),list) or not all(isinstance(项,str) for 项 in 快照.get(键,[])):
            raise 团队状态损坏(f'任务 {键} 必须是字符串数组')
    结果={
        'id':校验任务标识(快照.get('id')),
        'revision':快照['revision'],
        'subject':快照['subject'],
        'description':快照['description'],
        'status':快照.get('status'),
        'blockedBy':[校验任务标识(标识) for 标识 in 快照.get('blockedBy',[])],
        'writeScopes':list(快照.get('writeScopes',[])),
    }
    #状态只认这四态
    if 结果['status'] not in ('pending','in_progress','completed','deleted'):
        raise 团队状态损坏('任务状态非法')
    if 快照.get('ownerId') is not None:
        结果['ownerId']=校验会话标识(快照['ownerId'])
    if 快照.get('ownerName') is not None:
        if 'ownerId' not in 结果:
            raise 团队状态损坏('任务 ownerName 必须有 ownerId')
        结果['ownerName']=快照['ownerName']
    return 结果

def 解析持久团队值(种类:str,解析器:可调用,值:object)->object:
    '解码一个持久 Team 值，并把失败保留为 cause'
    try:
        return 解析器(值)
    except Exception as 错误:
        包装=团队状态损坏(f'持久化的 Agent Teams {种类} 载荷非法')
        包装.__cause__=错误
        raise 包装

def 应用开关(状态:dict,事件:会话事件)->dict:
    '记录保存的 Team 开关；继承前缀内的选择不影响本根'
    if 事件.序号<状态['inheritedEventCount']:
        return 状态
    数据=解析持久团队值('team/mode',_校验开关载荷,事件.数据)
    return {**状态,'enabled':数据['enabled']}

def _校验开关载荷(数据:object)->dict:
    'team/mode 载荷必须有布尔 enabled'
    if not isinstance(数据,dict) or not isinstance(数据.get('enabled'),bool):
        raise 团队状态损坏('team/mode 载荷非法')
    return {'enabled':数据['enabled']}

def _校验任务事件(数据:object)->dict:
    'team/task 的当前版本载荷'
    if not isinstance(数据,dict) or 数据.get('version')!=2:
        raise 团队状态损坏('不支持的任务事件版本')
    return {'version':2,'teamId':校验团队标识(数据.get('teamId')),'task':校验任务快照(数据.get('task'))}

def _校验选择器(数据:object)->dict:
    '事件的 version 与 teamId 选择器'
    if not isinstance(数据,dict):
        raise 团队状态损坏('Agent Teams 事件非法')
    版本=数据.get('version')
    if not isinstance(版本,int) or isinstance(版本,bool) or 版本<0:
        raise 团队状态损坏('事件版本非法')
    return {'version':版本,'teamId':校验团队标识(数据.get('teamId'))}

def 应用任务(状态:dict,任务快照:dict)->dict:
    '整体替换一条任务快照，并校验版本连续与整图合法'
    任务=团队任务.从原始(任务快照)
    既有=[]
    for 项 in 状态['tasks']:
        既有.append(团队任务.从原始(项))
    下标=None
    序号=0
    for 候选 in 既有:
        if 候选.标识==任务.标识:
            下标=序号
            break
        序号+=1
    先前=既有[下标] if 下标 is not None else None
    if 先前 is None and 任务.修订!=1:
        raise 团队状态损坏(f'团队任务 {任务.标识!r} 必须从修订 1 开始')
    if 先前 is not None and 任务.修订!=先前.修订+1:
        raise 团队状态损坏(f'团队任务 {任务.标识!r} 的修订不连续')
    断言任务图候选(既有,任务)
    任务表=list(状态['tasks'])
    新快照=任务.转字典()
    if 下标 is None:
        任务表.append(新快照)
    else:
        任务表[下标]=新快照
    当前号=状态['nextTaskNumber'] if 'nextTaskNumber' in 状态 else 1
    return {**状态,'tasks':任务表,'nextTaskNumber':_推进任务号(当前号,任务.标识)}

def _推进任务号(当前号:int,任务标识:str)->int:
    '按任务 id 的数字后缀推进下一个可用号'
    匹配=数字任务标识模式.match(任务标识)
    if 匹配 is None:
        return 当前号
    return max(当前号,int(匹配.group(1))+1)

def 应用投影事件(状态:dict,事件:会话事件)->dict:
    '增量应用一条会话事件；Team 域被拒绝时停在失败状态并记下原因'
    #team/mode 始终尝试记开关
    try:
        if 事件.类型=='team/mode':
            return 应用开关(状态,事件)
        #已经失败，或类型不是 team/task，就保持原状态
        if 'failure' in 状态 or 事件.类型!='team/task':
            return 状态
        选择器=解析持久团队值('team/task',_校验选择器,事件.数据)
        if 选择器['teamId']!=状态['id']:
            return 状态
        if 选择器['version']!=2:
            raise 团队状态损坏(f'不支持的 Agent Teams 事件版本 {选择器["version"]}')
        载荷=解析持久团队值('team/task',_校验任务事件,事件.数据)
        下一=应用任务(状态,载荷['task'])
        #第一条任务事件把还没保存的开关视为开启
        if 'enabled' not in 下一:
            下一['enabled']=True
        return 下一
    except Exception as 错误:
        return {**状态,'failure':错误文案(错误)}

def 初始化投影(头:dict,继承事件数:int=0)->dict:
    '按会话头初始化 Team 状态'
    return 空团队状态(头['id'],继承事件数)

def 应用投影(状态:dict,事件:会话事件)->dict:
    '投影定义的 apply 入口'
    return 应用投影事件(状态,事件)

def 构建团队投影(状态:dict)->dict:
    '只含耐久事实的客户端视图：保存的开关与未删除任务。出口是投影线协议字典'
    任务列表=[]
    for 项 in 状态['tasks']:
        任务列表.append(团队任务.从原始(项))
    视图任务=[]
    for 任务 in 任务列表:
        if not 任务.是删除():
            视图任务.append(投影任务视图({'tasks':任务列表},任务).转字典())
    视图={
        'enabled':'enabled' in 状态 and 状态['enabled'] is True,#缺省或非布尔都视为关
        'tasks':视图任务,
    }
    if 'failure' in 状态:
        视图['failure']=状态['failure']
    return 视图

def 团队投影视图(状态:dict)->dict:
    '只含耐久事实的客户端视图。只被读取，不参与状态机'
    return 构建团队投影(状态)

团队投影定义=投影定义(
    'agentTeam',7,None,初始化投影,应用投影,团队投影视图,
)
