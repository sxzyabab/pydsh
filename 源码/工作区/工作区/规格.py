'工作区域声明：记录形态与域规格。落盘字典只在从原始与转字典出现'
from __future__ import annotations
from dataclasses import dataclass as 数据类
from ...存储.存储域 import 域声明,域表,全局槽
from .异常 import 工作区错误

__all__=[
    '工作区记录字段','工作区域状态字段','工作区记录','工作区域状态','挂起变更','工作区域规格',
]

工作区记录字段=('path','title','sessionIds','createdAt','updatedAt')
工作区域状态字段=('initialized','workspaceIds','archivedSessionIds','pinnedSessionIds')


@数据类(frozen=True)
class 工作区记录:
    '一份落盘的工作区账本'
    路径:str
    标题:str
    会话标识:tuple
    创建时刻:str
    最近变更:str

    @classmethod
    def 从原始(类,记录:dict)->工作区记录:
        '从落盘字典读出记录'
        if type(记录) is not dict:
            raise TypeError('工作区记录必须是 dict')
        for 字段名 in 工作区记录字段:
            if 字段名 not in 记录:
                raise KeyError(f'工作区记录缺少 {字段名}')
        if not isinstance(记录['sessionIds'],list):
            raise TypeError('工作区记录的 sessionIds 必须是 list')
        return 类(
            记录['path'],记录['title'],tuple(记录['sessionIds']),
            记录['createdAt'],记录['updatedAt'],
        )

    def 转字典(自身)->dict:
        '写成落盘字典'
        return {
            'path':自身.路径,
            'title':自身.标题,
            'sessionIds':list(自身.会话标识),
            'createdAt':自身.创建时刻,
            'updatedAt':自身.最近变更,
        }

    def 换(自身,路径:str|None=None,标题:str|None=None,会话标识:tuple|None=None,创建时刻:str|None=None,最近变更:str|None=None)->工作区记录:
        '交出一份改过字段的新记录'
        return 工作区记录(
            自身.路径 if 路径 is None else 路径,
            自身.标题 if 标题 is None else 标题,
            自身.会话标识 if 会话标识 is None else 会话标识,
            自身.创建时刻 if 创建时刻 is None else 创建时刻,
            自身.最近变更 if 最近变更 is None else 最近变更,
        )


@数据类(frozen=True)
class 挂起变更:
    '创建或删除写到一半留下的标记'
    操作:str
    工作区标识:str

    @classmethod
    def 从原始(类,挂起:dict)->挂起变更:
        '从落盘字典读出挂起变更'
        if type(挂起) is not dict:
            raise ValueError('非法的 pendingMutation')
        if ('operation' not in 挂起) or 挂起['operation'] not in ('create','delete') or 'workspaceId' not in 挂起:
            raise ValueError('非法的 pendingMutation')
        return 类(挂起['operation'],挂起['workspaceId'])

    def 转字典(自身)->dict:
        '写成落盘字典'
        return {'operation':自身.操作,'workspaceId':自身.工作区标识}


@数据类(frozen=True)
class 工作区域状态:
    '工作区域的全局状态'
    已引导:bool
    工作区标识:tuple
    归档会话标识:tuple
    钉住会话标识:tuple
    挂起:挂起变更|None=None

    @classmethod
    def 从原始(类,状态:dict)->工作区域状态:
        '从落盘字典读出全局状态。缺席的归档与钉住当成空列'
        if type(状态) is not dict:
            raise TypeError('工作区域状态必须是 dict')
        if 'initialized' not in 状态 or 'workspaceIds' not in 状态:
            raise KeyError('工作区域状态缺少必填字段')
        if not isinstance(状态['workspaceIds'],list):
            raise TypeError('workspaceIds 必须是 list')
        归档=状态['archivedSessionIds'] if 'archivedSessionIds' in 状态 else []
        钉住=状态['pinnedSessionIds'] if 'pinnedSessionIds' in 状态 else []
        挂起=None
        if 'pendingMutation' in 状态 and 状态['pendingMutation'] is not None:
            挂起=挂起变更.从原始(状态['pendingMutation'])
        return 类(状态['initialized'],tuple(状态['workspaceIds']),tuple(归档),tuple(钉住),挂起)

    def 转字典(自身)->dict:
        '写成落盘字典。没有挂起时省略该键'
        结果={
            'initialized':自身.已引导,
            'workspaceIds':list(自身.工作区标识),
            'archivedSessionIds':list(自身.归档会话标识),
            'pinnedSessionIds':list(自身.钉住会话标识),
        }
        if 自身.挂起 is not None:
            结果['pendingMutation']=自身.挂起.转字典()
        return 结果

    def 换(自身,已引导:bool|None=None,工作区标识:tuple|None=None,归档会话标识:tuple|None=None,钉住会话标识:tuple|None=None,挂起:挂起变更|None=None,清挂起:bool=False)->工作区域状态:
        '交出一份改过字段的新状态'
        下一挂起=自身.挂起
        if 清挂起:
            下一挂起=None
        elif 挂起 is not None:
            下一挂起=挂起
        return 工作区域状态(
            自身.已引导 if 已引导 is None else 已引导,
            自身.工作区标识 if 工作区标识 is None else 工作区标识,
            自身.归档会话标识 if 归档会话标识 is None else 归档会话标识,
            自身.钉住会话标识 if 钉住会话标识 is None else 钉住会话标识,
            下一挂起,
        )


def _校验工作区记录(记录:dict)->dict:
    '存储域模式入口：校验后仍按落盘字典交回'
    return 工作区记录.从原始(记录).转字典()


def _校验工作区域状态(状态:dict)->dict:
    '存储域模式入口：校验后仍按落盘字典交回'
    return 工作区域状态.从原始(状态).转字典()


工作区域规格=域声明(
    名称='workspace',
    版本=2,
    表声明项=(('workspaces',域表(_校验工作区记录)),),
    全局=全局槽(_校验工作区域状态,{'initialized':False,'workspaceIds':[],'archivedSessionIds':[],'pinnedSessionIds':[]}),
)
