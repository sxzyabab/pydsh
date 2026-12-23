'把份额与三份存储快照读成一轮浏览要用的字段。这里只有纯函数与一份只读数据类'
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
import time
from dataclasses import dataclass as 数据类
from .树 import (
    未分组键,扁平会话顺序键,主视图会话号,工作区显示标题,
    按近因排序,合并手动顺序,当前空白置顶,会话成员标识,
)
if 仅类型检查:
    from ...内核.会话 import 会话存储
    from ...工作区.工作区 import 工作区注册表
    from ..ui_会话 import 会话界面
    from ..ui_布局 import 布局控制器
    from .存储 import 工作区查看存储
    from .快捷键 import 工作区快捷控制

__all__=[
    '默认工作区名','快捷状态规格','读快捷状态','读浏览快照',
]


默认工作区名='默认工作区'#自动目录建出来的工作区在界面上叫这个


@数据类(frozen=True)
class 快捷状态规格:
    '工作区快捷命令提出的请求。搜索只增，添加在目录忙时不响'
    搜索请求:int=0
    添加请求:bool=False
    目录忙:bool=False
    改名目标:object=None


@数据类(frozen=True)
class 浏览快照:
    '一轮浏览区的全部只读字段'
    是否宽栏:bool
    分组:str
    排序:str
    归档筛选:str
    展开表:dict
    列表:dict
    状态表:dict
    工作区列:list
    归档号:list
    置顶号:list
    有序工作区:list
    有序未分组:list
    有序扁平:list
    活动顺序:dict
    主号:object
    面板开:bool
    可添加:bool
    现在:int
    快捷:快捷状态规格
    搜索快捷:object
    新建快捷:object
    添加快捷:object
    行态:dict


def 读快捷状态(属性:dict)->快捷状态规格:
    '工作区快捷控制的快照，缺席按初始值'
    控制:工作区快捷控制|None=属性.get('快捷控制')
    if 控制 is None:
        return 快捷状态规格()
    状态=控制.读快照()
    return 快捷状态规格(
        搜索请求=状态.搜索请求,
        添加请求=状态.添加请求,
        目录忙=状态.目录忙,
        改名目标=状态.改名目标,
    )


def 读会话状态表(属性:dict)->dict:
    '每个会话的运行态、待处理与未读。uiSession 按会话给，这里汇成一张表'
    面:会话界面|None=属性.get('uiSession')
    if 面 is None:
        return {}
    表={}
    会话面:会话存储=属性['会话面']
    for 标识 in 会话面.list.取快照()['ids']:
        值=面.读状态(标识)
        if 值 is not None:
            表[标识]=值
    return 表


def 找快捷(行列:list|None,标识:str)->dict|None:
    '快捷键目录里按命令标识取一行'
    for 行 in 行列 or []:
        if 行['id']==标识:
            return 行
    return None


def 读浏览快照(属性:dict)->浏览快照:
    '读份额与三份存储，算出一轮要用的全部字段'
    # 读查看、会话和工作区，标题换成显示名
    存储:工作区查看存储=属性['存储']
    查看=存储.读快照()
    会话面:会话存储=属性['会话面']
    工作区注册:工作区注册表=属性['工作区']
    工作区快照=工作区注册.读列表()
    列表=会话面.list.取快照()
    工作区列=[]
    for 工作区 in 工作区快照.条目:
        拷贝=工作区.转字典()
        拷贝['title']=工作区显示标题(工作区.标题,默认工作区名)
        工作区列.append(拷贝)
    归档号=list(工作区快照.归档会话标识)
    置顶号=list(工作区快照.钉住会话标识)
    行态={
        'pinnedSessionIds':置顶号,
        'archivedSessionIds':归档号,
        'archivedFilter':查看.归档筛选,
    }
    主号=主视图会话号(列表)
    当前空白=None
    if 主号 is not None:
        主记录=列表['byId'].get(主号)
        if 主记录 is not None and 主记录.get('blank'):
            当前空白=主号
    # 未入账的归未分组，按当前排序排成员
    已入账=set()
    for 工作区 in 工作区列:
        for 号 in 工作区.get('sessionIds') or []:
            已入账.add(号)
    未分组成员=[号 for 号 in 列表['ids']
        if 号 in 列表['byId'] and 号 not in 已入账]

    def 排成员(成员号:list,账本键:object)->list:
        '按当前排序得到这一本的顺序，选中的空白排最前'
        if 查看.排序=='updated':
            基=按近因排序(成员号,列表['byId'])
        else:
            基=合并手动顺序(成员号,查看.手动顺序.get(账本键),列表['byId'],行态)
        空白=当前空白 if 当前空白 is not None and 当前空白 in 成员号 else None
        return 当前空白置顶(基,空白)

    有序工作区=[]
    for 工作区 in 工作区列:
        拷贝=dict(工作区)
        拷贝['sessionIds']=排成员(工作区.get('sessionIds') or [],工作区['workspaceId'])
        有序工作区.append(拷贝)
    有序未分组=排成员(未分组成员,未分组键)
    有序扁平=排成员(会话成员标识(列表),扁平会话顺序键)
    活动顺序={工作区['workspaceId']:工作区['sessionIds'] for 工作区 in 有序工作区}
    活动顺序[未分组键]=有序未分组
    活动顺序[扁平会话顺序键]=有序扁平
    # 面板是否打开、能否添加，以及三条快捷键
    布局:布局控制器|None=属性.get('布局')
    面板开=布局 is not None and 布局.读活动面板标识() is not None
    槽位:object=属性.get('槽位')
    可添加=槽位 is not None and len(槽位.entries(属性['目录流洞']))>0
    快捷列=属性['快捷键'].读目录() if '快捷键' in 属性 else []
    return 浏览快照(
        是否宽栏=属性.get('wide') is not False,
        分组=查看.分组,
        排序=查看.排序,
        归档筛选=查看.归档筛选,
        展开表=dict(查看.分组展开),
        列表=列表,
        状态表=读会话状态表(属性),
        工作区列=工作区列,
        归档号=归档号,
        置顶号=置顶号,
        有序工作区=有序工作区,
        有序未分组=有序未分组,
        有序扁平=有序扁平,
        活动顺序=活动顺序,
        主号=主号,
        面板开=面板开,
        可添加=可添加,
        现在=int(time.time()*1000),
        快捷=读快捷状态(属性),
        搜索快捷=找快捷(快捷列,'session.search'),
        新建快捷=找快捷(快捷列,'session.new'),
        添加快捷=找快捷(快捷列,'workspace.add'),
        行态=行态,
    )
