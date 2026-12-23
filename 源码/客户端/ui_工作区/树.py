'从工作区与会话顺序推出浏览树。未入账的会话落在未分组，空白会话只留当前选中的那一条'
from __future__ import annotations
from dataclasses import dataclass as 数据类
from datetime import datetime
from ...基础设施.通用工具 import 当前毫秒
from ...工具.工作区路径 import 工作区标题自

@数据类(frozen=True)
class 近因项:
    '排序用的会话号和更新时间'
    标识:object
    更新时刻:object

__all__=[
    '未分组键','扁平会话顺序键','自动工作区目录名',
    '会话所属组','主视图会话号','工作区标签','工作区显示标题','解析创建时刻',
    '按近因排序','合并手动顺序','当前空白置顶','最近祖先目录',
    '派生分组','派生组深度','建父子表',
    '派生扁平','派生检索结果','会话成员标识',
]

未分组键=''#不在任何工作区里的会话用空键
扁平会话顺序键='__flat_session_order__'#无层级扁平列表的本地账本键
自动工作区目录名='default-workspace'#首次使用自动建立的目录名，界面上换成默认名


def 工作区显示标题(标题:str,默认名:str)->str:
    '还带着自动目录名的工作区显示默认名，其余原样'
    return 默认名 if 标题==自动工作区目录名 else 标题


def 会话所属组(工作区列:list,会话号:object)->object:
    '会话属于哪个浏览组。没有工作区记账时是未分组'
    for 工作区 in 工作区列:
        if 会话号 in 工作区['sessionIds']:
            return 工作区['workspaceId']
    return 未分组键


def 主视图会话号(列表:dict)->object:
    '主视图正持有的那一条会话，没有就是 None'
    for 会话 in 列表['byId'].values():
        保留=会话.get('retainedBy') or {}
        主=保留.get('mainView')
        if 主 is not None and 主>0:
            return 会话['id']
    return None


def 工作区标签(目录:str|None)->str:
    '目录的展示名是路径末段。未分组是空串'
    if 目录 is None or 目录=='':
        return ''
    末段=工作区标题自(目录)
    return 末段 if 末段!='' else 目录


def 解析创建时刻(原文:object)->float|None:
    '宿主记录里的 ISO-8601 时间串折成毫秒。解析不了就是 None'
    if type(原文) is not str or 原文=='':
        return None
    try:
        return datetime.fromisoformat(原文.replace('Z','+00:00')).timestamp()*1000
    except ValueError:
        return None


def 按近因排序(会话号列:list,摘要表:dict)->list:
    '已知成员按更新时间从新到旧。没有摘要的先不出现，时间相同按会话号'
    行=[近因项(标识=标识,更新时刻=摘要表[标识]['updatedAt'])
        for 标识 in 会话号列 if 标识 in 摘要表]

    def 近因键(项:近因项)->tuple:
        '新的在前，会话号小的在前'
        return (-项.更新时刻,项.标识)

    行.sort(key=近因键)
    return [项.标识 for 项 in 行]


def 合并手动顺序(成员号列:list,已存顺序:list|None,摘要表:dict,行态:dict|None=None)->list:
    '已存的相对顺序保留。新的普通分叉插到源前面。置顶在前，归档在后'
    # 已存顺序里还在的成员按原相对顺序留下
    成员={标识:标识 for 标识 in 成员号列}
    已含=set()
    有序=[]
    for 键 in (已存顺序 or []):
        标识=成员.get(键)
        if 标识 is None or 键 in 已含:
            continue
        有序.append(标识)
        已含.add(键)
    # 置顶提前，没排过的按近因分成普通和归档
    归档集=set(行态['archivedSessionIds']) if 行态 is not None else set()
    置顶号列=行态['pinnedSessionIds'] if 行态 is not None else []
    置顶=[]
    for 会话号 in 置顶号列:
        标识=成员.get(会话号)
        if (标识 is None or 标识 in 已含 or 标识 in 归档集
                or 标识 not in 摘要表):
            continue
        置顶.append(标识)
        已含.add(标识)
    缺的=[标识 for 标识 in 成员.values() if 标识 not in 已含]
    普通=[]
    归档=[]
    for 标识 in 按近因排序(缺的,摘要表):
        (归档 if 标识 in 归档集 else 普通).append(标识)
    结果=置顶+有序+普通+归档
    # 普通段里的新分叉挪到父会话前面
    待安放=set(普通)

    def 安放分叉(标识:object):
        '新分叉插到父会话前面，不打乱已经排好的相对顺序'
        if 标识 not in 待安放:
            return
        待安放.remove(标识)
        父号=(摘要表.get(标识) or {}).get('parentId')
        if 父号 is None or 父号==标识 or 父号 not in 结果:
            return
        安放分叉(父号)
        结果.pop(结果.index(标识))
        结果.insert(结果.index(父号),标识)

    for 标识 in list(reversed(普通)):
        安放分叉(标识)
    return 结果


def 当前空白置顶(顺序:list,当前空白:object)->list:
    '选中的空白新会话始终排在这一本的最前'
    if 当前空白 is None:
        return list(顺序)
    return [当前空白]+[标识 for 标识 in 顺序 if 标识!=当前空白]


def 会话可见(会话:dict,当前:object,归档集:set,归档筛选:str)->bool:
    '子智能体不进树，空白会话只留当前那条，归档按筛选'
    if 会话.get('origin')=='subagent':
        return False
    if 会话.get('blank') is True and 会话['id']!=当前:
        return False
    if 归档筛选=='default':
        return 会话['id'] not in 归档集
    if 归档筛选=='show':
        return True
    if 归档筛选=='only':
        return 会话['id'] in 归档集
    raise ValueError('归档筛选状态不认识：'+repr(归档筛选))


def 分段成员(成员列:list,置顶集:set,归档集:set)->list:
    '空白占位在最前，然后是未归档的置顶，其余保持原顺序'
    占位=[]
    领先=[]
    其余=[]
    for 成员 in 成员列:
        if 成员.get('blank') is True:
            占位.append(成员)
        elif 成员['id'] not in 归档集 and 成员['id'] in 置顶集:
            领先.append(成员)
        else:
            其余.append(成员)
    return 占位+领先+其余


def 会话标题(会话:dict)->str:
    '空白会话不带标题。没命名的历史也是空串，交给界面写未命名'
    if 会话.get('blank') is True:
        return ''
    标题=会话.get('title')
    return 标题.strip() if type(标题) is str else ''


def 可见待处理(种类:object)->str|None:
    '只有审批、计划待审、提问这三种上到行上'
    if 种类 in ('approval','plan-review','question'):
        return 种类
    return None


def 运行子数(列表:dict,父号:object,状态表:dict|None)->int:
    '已载入的子智能体名录里正在跑的直接子代个数'
    投影=(列表.get('projectionsBySession') or {}).get(父号) or {}
    名录=(投影.get('values') or {}).get('subagentCatalog')
    if type(名录) is not list:
        return 0
    个数=0
    for 子 in 名录:
        子号=子.get('id')
        态=(状态表 or {}).get(子号)
        if type(态) is dict and 态.get('running') is not None:
            在跑=态['running']
        else:
            在跑=列表['byId'].get(子号,{}).get('running')
        if 在跑 is True:
            个数=个数+1
    return 个数


def 会话节点(会话:dict,列表:dict,状态表:dict|None,置顶集:set,归档集:set)->dict:
    '一条会话行要用的字段'
    态=(状态表 or {}).get(会话['id'])
    待处理=None
    在跑=会话.get('running')
    完成未读=False
    if type(态) is dict:
        交互=态.get('pendingInteraction') or {}
        if type(交互) is dict:
            待处理=可见待处理(交互.get('kind'))
        if 态.get('running') is not None:
            在跑=态['running']
        完成未读=态.get('completionUnread') is True
    节点={
        'id':会话['id'],
        'title':会话标题(会话),
        'blank':会话.get('blank') is True,
        'running':在跑 is True,
        'runningSubagentCount':运行子数(列表,会话['id'],状态表),
        'completed':完成未读,
        'pinned':会话['id'] not in 归档集 and 会话['id'] in 置顶集,
        'archived':会话['id'] in 归档集,
        'updatedAt':会话['updatedAt'],
    }
    if 待处理 is not None:
        节点['pendingInteraction']=待处理
    return 节点


def 派生分组(列表:dict,工作区列:list,行态:dict,状态表:dict,视图:dict)->list:
    '展开的组才填会话行。只看归档时，没有可见成员的组不出现'
    # 每个工作区只收当前筛选下可见的会话
    归档集=set(行态['archivedSessionIds'])
    置顶集=set(行态['pinnedSessionIds'])
    展开集=set(视图['expandedGroups'])
    当前=主视图会话号(列表)
    当前组=None if 当前 is None else 会话所属组(工作区列,当前)
    归档筛选=行态['archivedFilter']
    已入账=set()
    组列=[]
    for 工作区 in 工作区列:
        成员=[]
        for 标识 in 工作区['sessionIds']:
            摘要=列表['byId'].get(标识)
            if 摘要 is None:
                continue
            已入账.add(标识)
            if not 会话可见(摘要,当前,归档集,归档筛选):
                continue
            成员.append(摘要)
        if 归档筛选=='only' and len(成员)==0:
            continue
        组列.append({
            'key':工作区['workspaceId'],
            'workspaceId':工作区['workspaceId'],
            'cwd':工作区['path'],
            'createdAt':解析创建时刻(工作区.get('createdAt')),
            'label':工作区['title'],
            'sessions':成员,
        })
    # 没进任何工作区的放进未分组
    散落=[]
    for 标识 in 列表['ids']:
        摘要=列表['byId'].get(标识)
        if 摘要 is None or 标识 in 已入账:
            continue
        if not 会话可见(摘要,当前,归档集,归档筛选):
            continue
        散落.append(摘要)
    if len(散落)>0:
        按号={会话['id']:会话 for 会话 in 散落}
        散落号列=[会话['id'] for 会话 in 散落]
        未分组顺序=视图.get('ungroupedOrder')
        if 未分组顺序 is None:
            号列=按近因排序(散落号列,列表['byId'])
        else:
            号列=合并手动顺序(散落号列,未分组顺序,列表['byId'])
        组列.append({
            'key':未分组键,'workspaceId':None,'cwd':None,'createdAt':None,
            'label':'',
            'sessions':[按号[标识] for 标识 in 号列 if 标识 in 按号],
        })
    # 按展开集填行，并标出含当前会话的组
    结果=[]
    for 组 in 组列:
        展开=组['key'] in 展开集
        行=[]
        if 展开:
            for 会话 in 分段成员(组['sessions'],置顶集,归档集):
                行.append(会话节点(会话,列表,状态表,置顶集,归档集))
        结果.append({
            'key':组['key'],
            'workspaceId':组['workspaceId'],
            'cwd':组['cwd'],
            'createdAt':组['createdAt'],
            'label':组['label'],
            'sessionCount':len(组['sessions']),
            'expanded':展开,
            'containsCurrent':组['key']==当前组,
            'sessions':行,
        })
    return 结果


def 派生可见会话号(列表:dict,归档号列:list,归档筛选:str)->list:
    '扁平列表里可见的会话号，顺序跟列表走'
    归档集=set(归档号列)
    当前=主视图会话号(列表)
    结果=[]
    for 标识 in 列表['ids']:
        摘要=列表['byId'].get(标识)
        if 摘要 is not None and 会话可见(摘要,当前,归档集,归档筛选):
            结果.append(标识)
    return 结果


def 会话成员标识(列表:dict)->list:
    '扁平列表的完整成员，含归档，只留当前空白'
    return 派生可见会话号(列表,[],'show')


def 派生扁平(列表:dict,会话号列:list,行态:dict,状态表:dict)->list:
    '按给定顺序出扁平行，置顶段提前'
    归档集=set(行态['archivedSessionIds'])
    置顶集=set(行态['pinnedSessionIds'])
    当前=主视图会话号(列表)
    成员=[]
    for 标识 in 会话号列:
        会话=列表['byId'].get(标识)
        if 会话 is not None and 会话可见(
                会话,当前,归档集,行态['archivedFilter']):
            成员.append(会话)
    return [会话节点(会话,列表,状态表,置顶集,归档集)
        for 会话 in 分段成员(成员,置顶集,归档集)]


def 派生检索结果(列表:dict,工作区列:list,查询:str,归档号列:list,归档筛选:str,状态表:dict,内容:dict,上限:int)->dict:
    '标题和目录的本地命中在前，宿主内容命中按原顺序补上。重复的会话带上摘录'
    # 空词直接没有结果
    词=查询.strip().lower()
    if 词=='':
        return {'items':[],'hasMore':False}
    # 先对上工作区名，再收标题或目录里的本地命中
    归档集=set(归档号列)
    当前=主视图会话号(列表)
    工作区名={}
    for 工作区 in 工作区列:
        for 会话号 in 工作区['sessionIds']:
            if 会话号 not in 工作区名:
                工作区名[会话号]=工作区['title']

    def 标签(摘要:dict)->str:
        '工作区标题，没有就用目录末段'
        已有=工作区名.get(摘要['id'])
        return 已有 if 已有 is not None else 工作区标签(摘要.get('cwd'))

    内容项列=内容.get('items') or []
    内容表={}
    for 项 in 内容项列:
        if 项['sessionId'] not in 内容表:
            内容表[项['sessionId']]=项
    本地表={}
    for 标识 in 列表['ids']:
        摘要=列表['byId'].get(标识)
        if 摘要 is None or 摘要.get('blank'):
            continue
        if not 会话可见(摘要,当前,归档集,归档筛选):
            continue
        if 词 in 会话标题(摘要).lower() or 词 in 标签(摘要).lower():
            本地表[标识]=摘要
    # 本地命中在前，宿主内容命中补上，同一会话只留一次
    有序=[]
    已含=set()

    def 放入(摘要:dict):
        '同一会话只放一次'
        if 摘要['id'] in 已含:
            return
        已含.add(摘要['id'])
        有序.append(摘要)

    for 标识 in 按近因排序(list(本地表),列表['byId']):
        放入(本地表[标识])
    for 项 in 内容项列:
        摘要=列表['byId'].get(项['sessionId'])
        if 摘要 is None or 摘要.get('blank'):
            continue
        if 会话可见(摘要,当前,归档集,归档筛选):
            放入(摘要)
    条目=[]
    for 摘要 in 有序[:上限]:
        行=会话节点(摘要,列表,状态表,set(),归档集)
        行['workspace']=标签(摘要)
        命中=内容表.get(摘要['id'])
        if 命中 is not None:
            行['snippet']=命中.get('snippet')
        条目.append(行)
    return {
        'items':条目,
        'hasMore':内容.get('hasMore') is True or len(有序)>上限,
    }


def 最近祖先目录(路径:str,父列:list)->str|None:
    '最近的已登记祖先目录。工作区自己的目录不算，大小写敏感'

    def 比较形(值:str)->str:
        '比较用的路径。Windows 才把反斜杠换成斜杠'
        是窗=len(值)>=3 and 值[0].isalpha() and 值[1]==':' and 值[2] in '/\\'
        文=值.replace('\\','/') if 是窗 or 值.startswith('\\\\') else 值
        while 文.endswith('/'):
            文=文[:-1]
        return 文

    子=比较形(路径)
    主人=None
    长度=-1
    for 父 in 父列:
        根=比较形(父)
        if len(根)>长度 and 子!=根 and 子.startswith(根+'/'):
            主人=父
            长度=len(根)
    return 主人


def 建父子表(组列:list,嵌套:object)->dict:
    '按目录包含关系建父子表。非嵌套模式全为顶层'
    if 嵌套 is not True:
        return {组['key']:None for 组 in 组列}
    路径到键={组['cwd']:组['key'] for 组 in 组列 if 组['cwd'] is not None}
    路径列=list(路径到键)
    父子={}
    for 组 in 组列:
        if 组['cwd'] is None:
            父子[组['key']]=None
            continue
        父路径=最近祖先目录(组['cwd'],路径列)
        父键=None if 父路径 is None else 路径到键[父路径]
        父子[组['key']]=None if 父键==组['key'] else 父键
    return 父子


def 祖先组键(组列:list,当前组键:object,嵌套:object)->set:
    '当前组的所有祖先组键。非嵌套模式为空'
    if 当前组键 is None:
        return set()
    父子=建父子表(组列,嵌套)
    结果=set()
    键=父子.get(当前组键)
    while 键 is not None and 键 not in 结果:
        结果.add(键)
        键=父子.get(键)
    return 结果


def 派生组深度(组列:list,嵌套:object)->list:
    '按渲染顺序给出（组，缩进深度）。折叠的组不再深入它的子组'
    父子=建父子表(组列,嵌套)
    子映射={}
    顶层=[]
    for 组 in 组列:
        父=父子.get(组['key'])
        if 父 is None:
            顶层.append(组)
        else:
            子映射.setdefault(父,[]).append(组)
    结果=[]

    def 走(组:dict,深度:int):
        '先父后子，只走展开了的父'
        结果.append((组,深度))
        if 组['expanded'] is not True:
            return
        for 子组 in 子映射.get(组['key'],[]):
            走(子组,深度+1)

    for 组 in 顶层:
        走(组,0)
    return 结果
