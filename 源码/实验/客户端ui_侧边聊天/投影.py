'侧边会话的两份投影：来源记下自己开过哪些侧边会话，侧边会话记下自己来自哪一场'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from dataclasses import dataclass as 数据类
lazy from ...内核.会话 import 插件记录工具
lazy from ...会话.会话投影 import 投影定义
if 仅类型检查:
    from ...内核.会话 import 会话,会话事件
    from ...会话.会话投影 import 会话投影注册表

__all__=[
    '分叉记录名','侧边标记名',
    '侧边会话投影定义','侧边自身投影定义',
    '读取侧边会话标识','读取侧边来源',
    '记下侧边会话','记下侧边自身',
    '侧边会话状态','侧边自身状态',
]

分叉记录名='plugin:client-ui-sidechat/forked'#类型名是日志文法的一部分，保持原文
侧边标记名='plugin:client-ui-sidechat/side'

@数据类(frozen=True)
class 侧边会话状态:
    '来源这一侧：自己的标识，以及已经记下的子会话'
    自身标识:str
    标识表:tuple

@数据类(frozen=True)
class 侧边自身状态:
    '子会话这一侧：自己来自哪一场'
    来源标识:str

def 侧边会话初态(会话头:dict)->侧边会话状态:
    '来源这一侧：自己的标识，以及还没记过任何子会话'
    return 侧边会话状态(会话头['id'],())

def 侧边会话折叠(状态:侧边会话状态,事件:会话事件)->侧边会话状态:
    '只认来源等于本会话的分叉记录，且同一子会话只记一次'
    记录=插件记录工具.解析插件记录(事件)
    if 记录 is None or 记录['type']!=分叉记录名:
        return 状态
    数据=记录['data']
    if not isinstance(数据,dict):
        return 状态
    子标识=数据.get('childId')
    if 数据.get('sourceId')!=状态.自身标识:
        return 状态
    if not isinstance(子标识,str) or 子标识=='' or 子标识 in 状态.标识表:
        return 状态
    return 侧边会话状态(状态.自身标识,状态.标识表+(子标识,))

def 侧边会话视图(状态:侧边会话状态)->list:
    '界面上就是一串子会话标识，按第一次落记录的先后'
    return list(状态.标识表)

侧边会话投影定义=投影定义(
    'sideConversations',1,None,侧边会话初态,侧边会话折叠,侧边会话视图,
)

def 侧边自身初态(会话头:dict):
    '子会话这一侧：还没见标记时不知道自己是不是侧边会话'
    return None

def 侧边自身折叠(状态:侧边自身状态|None,事件:会话事件)->侧边自身状态|None:
    '标记在分叉时就该写死；后到的同类型记录同样收下，来源取最后一条'
    记录=插件记录工具.解析插件记录(事件)
    if 记录 is None or 记录['type']!=侧边标记名:
        return 状态
    数据=记录['data']
    if not isinstance(数据,dict):
        return 状态
    来源=数据.get('sourceId')
    if not isinstance(来源,str) or 来源=='':
        return 状态
    return 侧边自身状态(来源)

def 侧边自身视图(状态:侧边自身状态|None)->str|None:
    '界面读的是来源标识，不是整份状态'
    return None if 状态 is None else 状态.来源标识

侧边自身投影定义=投影定义(
    'sidechatSide',1,None,侧边自身初态,侧边自身折叠,侧边自身视图,
)

def 读取侧边会话标识(注册表:会话投影注册表,会话:会话|None)->list:
    '来源会话记过的侧边会话标识。会话不在线或没登记投影时是空表'
    if 会话 is None:
        return []
    状态=注册表.状态(会话,'sideConversations')
    return [] if 状态 is None else list(状态.标识表)

def 读取侧边来源(注册表:会话投影注册表,会话:会话|None)->str|None:
    '这一场是不是侧边会话；是就交出来源标识，否则 None'
    if 会话 is None:
        return None
    状态=注册表.状态(会话,'sidechatSide')
    return None if 状态 is None else 状态.来源标识

def 记下侧边会话(来源会话:会话,子标识:str,子创建于:object):
    '在来源日志里落一条分叉记录，来源与会话头一起交进去'
    插件记录工具.追加插件记录(来源会话,分叉记录名,{
        'sourceId':来源会话.id,
        'childId':子标识,
        'childCreatedAt':子创建于,
    })

def 记下侧边自身(子会话:会话,来源标识:str):
    '在子会话自己的日志里落一条标记，侧边身份只认这一条'
    插件记录工具.追加插件记录(子会话,侧边标记名,{'sourceId':来源标识})
