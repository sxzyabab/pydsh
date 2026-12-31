'工作区域声明：记录形态与域规格。落盘字典只在从原始与转字典出现'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from ...存储.存储域 import 域声明,域表,全局槽,校验函数模式
lazy from .异常 import 工作区错误

__all__=[
    '工作区记录字段','工作区域状态字段','工作区记录','目录工作区记录','工作区域状态',
    '挂起变更','环境记录','环境资源','迁移版本2到版本3','工作区域规格',
]

工作区记录字段=('title','defaultEnvironmentId','sessionIds','createdAt','updatedAt')
工作区域状态字段=('initialized','workspaceIds','archivedSessionIds','pinnedSessionIds')


@数据类(frozen=True)
class 环境资源:
    '环境里的一条有序资源。目前只有本机目录一种'
    种类:str
    路径:str

    @classmethod
    def 从原始(类,资源:dict)->环境资源:
        '从落盘字典读出资源'
        if type(资源) is not dict:
            raise TypeError('环境资源必须是 dict')
        if 资源['kind']!='dir':
            raise ValueError('环境资源的 kind 只能是 dir')
        return 类(资源['kind'],资源['path'])

    def 转字典(自身)->dict:
        '写成落盘字典'
        return {'kind':自身.种类,'path':自身.路径}


@数据类(frozen=True)
class 环境记录:
    '''一份落盘的工作区环境。

    资源有序，第一条是主目录。工作区按 defaultEnvironmentId 指向它。'''
    标识:str
    资源:tuple

    @classmethod
    def 从原始(类,记录:dict)->环境记录:
        '从落盘字典读出环境'
        if type(记录) is not dict:
            raise TypeError('环境记录必须是 dict')
        if 'id' not in 记录 or 'resources' not in 记录:
            raise KeyError('环境记录缺少 id 或 resources')
        if not isinstance(记录['resources'],list) or len(记录['resources'])==0:
            raise ValueError('环境记录的资源必须是非空数组')
        return 类(记录['id'],tuple(环境资源.从原始(资源) for 资源 in 记录['resources']))

    def 转字典(自身)->dict:
        '写成落盘字典'
        return {'id':自身.标识,'resources':[资源.转字典() for 资源 in 自身.资源]}

    def 主目录(自身)->str:
        '第一条资源就是主目录'
        return 自身.资源[0].路径


@数据类(frozen=True)
class 工作区记录:
    '一份落盘的工作区账本。它不记目录，只指向自己拥有的环境'
    标题:str
    默认环境标识:str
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
            记录['title'],记录['defaultEnvironmentId'],tuple(记录['sessionIds']),
            记录['createdAt'],记录['updatedAt'],
        )

    def 转字典(自身)->dict:
        '写成落盘字典'
        return {
            'title':自身.标题,
            'defaultEnvironmentId':自身.默认环境标识,
            'sessionIds':list(自身.会话标识),
            'createdAt':自身.创建时刻,
            'updatedAt':自身.最近变更,
        }

    def 换(自身,标题:str|None=None,默认环境标识:str|None=None,会话标识:tuple|None=None,创建时刻:str|None=None,最近变更:str|None=None)->工作区记录:
        '交出一份改过字段的新记录'
        return 工作区记录(
            自身.标题 if 标题 is None else 标题,
            自身.默认环境标识 if 默认环境标识 is None else 默认环境标识,
            自身.会话标识 if 会话标识 is None else 会话标识,
            自身.创建时刻 if 创建时刻 is None else 创建时刻,
            自身.最近变更 if 最近变更 is None else 最近变更,
        )


@数据类(frozen=True)
class 目录工作区记录:
    '版本 2 的工作区记录：记一个目录。只在启动改写前存在'
    路径:str
    标题:str
    会话标识:tuple
    创建时刻:str
    最近变更:str

    @classmethod
    def 从原始(类,记录:dict)->目录工作区记录:
        '从落盘字典读出旧记录'
        if type(记录) is not dict:
            raise TypeError('工作区记录必须是 dict')
        for 字段名 in ('path','title','sessionIds','createdAt','updatedAt'):
            if 字段名 not in 记录:
                raise KeyError(f'工作区记录缺少 {字段名}')
        return 类(
            记录['path'],记录['title'],tuple(记录['sessionIds']),
            记录['createdAt'],记录['updatedAt'],
        )

    def 转字典(自身)->dict:
        '写成落盘字典，保留旧形态等注册表改写'
        return {
            'path':自身.路径,
            'title':自身.标题,
            'sessionIds':list(自身.会话标识),
            'createdAt':自身.创建时刻,
            'updatedAt':自身.最近变更,
        }

    def 升级(自身,环境标识:str)->工作区记录:
        '把旧记录升成版本 3 记录，指向新生成的环境'
        return 工作区记录(自身.标题,环境标识,自身.会话标识,自身.创建时刻,自身.最近变更)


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


def 迁移版本2到版本3(表:dict)->dict:
    '''把版本 2 的「工作区记一个目录」改写成版本 3 的「工作区拥有一个环境」。

    每条旧记录生成一个只含一个目录资源的环境，工作区 id、标题、会话与顺序不变。
    已经是版本 3 形态的记录原样保留，只把它的环境收进环境表。'''
    环境表={}
    for 工作区标识,记录 in list(表['workspaces'].items()):
        if 'defaultEnvironmentId' in 记录:
            continue
        旧记录=目录工作区记录.从原始(记录)
        环境标识=工作区标识+'/env'
        环境表[环境标识]=环境记录(
            环境标识,(环境资源('dir',旧记录.路径),),
        ).转字典()
        表['workspaces'][工作区标识]=旧记录.升级(环境标识).转字典()
    表['environments']=环境表
    return 表


class 工作区规格工具:
    '存储域模式入口：校验后仍按落盘字典交回'

    @staticmethod
    def 校验工作区记录(记录:dict)->dict:
        '''存储域模式入口：校验后仍按落盘字典交回。

        版本 2 的旧记录也接受：它有 path 没有 defaultEnvironmentId，注册表启动时改写。'''
        if 'defaultEnvironmentId' not in 记录 and 'path' in 记录:
            return 目录工作区记录.从原始(记录).转字典()
        return 工作区记录.从原始(记录).转字典()

    @staticmethod
    def 校验环境记录(记录:dict)->dict:
        '存储域模式入口：校验后仍按落盘字典交回'
        return 环境记录.从原始(记录).转字典()

    @staticmethod
    def 校验工作区域状态(状态:dict)->dict:
        '存储域模式入口：校验后仍按落盘字典交回'
        return 工作区域状态.从原始(状态).转字典()

工作区域规格=域声明(
    名称='workspace',
    版本=3,
    兼容版本=(2,),
    表声明项=(
        ('workspaces',域表(校验函数模式(工作区规格工具.校验工作区记录))),
        ('environments',域表(校验函数模式(工作区规格工具.校验环境记录))),
    ),
    全局=全局槽(校验函数模式(工作区规格工具.校验工作区域状态),{'initialized':False,'workspaceIds':[],'archivedSessionIds':[],'pinnedSessionIds':[]}),
)
