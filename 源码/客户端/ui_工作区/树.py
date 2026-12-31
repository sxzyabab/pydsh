'从工作区与会话顺序推出浏览树。未入账的会话落在未分组，空白会话只留当前选中的那一条'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类

@数据类(frozen=True)
class 近因项:
    '排序用的会话号和更新时间'
    标识:object
    更新时刻:object

__all__=[
    '未分组键','扁平会话顺序键','自动工作区目录名',
    '浏览树工具',
]

未分组键=''#不在任何工作区里的会话用空键
扁平会话顺序键='__flat_session_order__'#无层级扁平列表的本地账本键
自动工作区目录名='default-workspace'#首次使用自动建立的目录名，界面上换成默认名


class 浏览树工具:
    '工作区浏览树的分组、排序与行字段'

    @staticmethod
    def 工作区显示标题(标题:str,默认名:str)->str:
        '还带着自动目录名的工作区显示默认名，其余原样'
        return 默认名 if 标题==自动工作区目录名 else 标题

    @staticmethod
    def 会话所属组(工作区列:list,会话号:object)->object:
        '会话属于哪个浏览组。没有工作区记账时是未分组'
        for 工作区 in 工作区列:
            if 会话号 in 工作区['sessionIds']:
                return 工作区['workspaceId']
        return 未分组键

    @staticmethod
    def 主视图会话号(列表:dict)->object:
        '主视图正持有的那一条会话，没有就是 None'
        for 会话 in 列表['byId'].values():
            保留=会话.get('retainedBy') or {}
            主=保留.get('mainView')
            if 主 is not None and 主>0:
                return 会话['id']
        return None

    @staticmethod
    def 按近因排序(会话号列:list,摘要表:dict)->list:
        '已知成员按更新时间从新到旧。没有摘要的先不出现，时间相同按会话号'
        行=[近因项(标识=标识,更新时刻=摘要表[标识]['updatedAt'])
            for 标识 in 会话号列 if 标识 in 摘要表]

        def 近因键(项:近因项)->tuple:
            '新的在前，会话号小的在前'
            return (-项.更新时刻,项.标识)

        行.sort(key=近因键)
        return [项.标识 for 项 in 行]

    @staticmethod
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
        for 标识 in 浏览树工具.按近因排序(缺的,摘要表):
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

    @staticmethod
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

    @staticmethod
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

    @staticmethod
    def 会话标题(会话:dict)->str:
        '空白会话不带标题。没命名的历史也是空串，交给界面写未命名'
        if 会话.get('blank') is True:
            return ''
        标题=会话.get('title')
        return 标题.strip() if type(标题) is str else ''

    @staticmethod
    def 会话节点(会话:dict,列表:dict,状态表:dict|None,置顶集:set,归档集:set)->dict:
        '一条会话行要用的字段'
        态=(状态表 or {}).get(会话['id'])
        待处理=None
        在跑=会话.get('running')
        完成未读=False
        if type(态) is dict:
            交互=态.get('pendingInteraction') or {}
            if type(交互) is dict:
                种类=交互.get('kind')
                if 种类 in ('approval','plan-review','question'):
                    待处理=种类
            if 态.get('running') is not None:
                在跑=态['running']
            完成未读=态.get('completionUnread') is True
        投影=(列表.get('projectionsBySession') or {}).get(会话['id']) or {}
        名录=(投影.get('values') or {}).get('subagentCatalog')
        if type(名录) is not list:
            运行子数=0
        else:
            运行子数=0
            for 子 in 名录:
                子号=子.get('id')
                子态=(状态表 or {}).get(子号)
                if type(子态) is dict and 子态.get('running') is not None:
                    在跑子=子态['running']
                else:
                    在跑子=列表['byId'].get(子号,{}).get('running')
                if 在跑子 is True:
                    运行子数=运行子数+1
        节点={
            'id':会话['id'],
            'title':浏览树工具.会话标题(会话),
            'blank':会话.get('blank') is True,
            'running':在跑 is True,
            'runningSubagentCount':运行子数,
            'completed':完成未读,
            'pinned':会话['id'] not in 归档集 and 会话['id'] in 置顶集,
            'archived':会话['id'] in 归档集,
            'updatedAt':会话['updatedAt'],
        }
        if 待处理 is not None:
            节点['pendingInteraction']=待处理
        return 节点

    @staticmethod
    def 会话成员标识(列表:dict)->list:
        '扁平列表的完整成员，含归档，只留当前空白'
        归档集=set()
        当前=浏览树工具.主视图会话号(列表)
        结果=[]
        for 标识 in 列表['ids']:
            摘要=列表['byId'].get(标识)
            if 摘要 is not None and 浏览树工具.会话可见(摘要,当前,归档集,'show'):
                结果.append(标识)
        return 结果

    @staticmethod
    def 派生扁平(列表:dict,会话号列:list,行态:dict,状态表:dict)->list:
        '按给定顺序出扁平行，置顶段提前'
        归档集=set(行态['archivedSessionIds'])
        置顶集=set(行态['pinnedSessionIds'])
        当前=浏览树工具.主视图会话号(列表)
        成员=[]
        for 标识 in 会话号列:
            会话=列表['byId'].get(标识)
            if 会话 is not None and 浏览树工具.会话可见(
                    会话,当前,归档集,行态['archivedFilter']):
                成员.append(会话)
        return [浏览树工具.会话节点(会话,列表,状态表,置顶集,归档集)
            for 会话 in 浏览树工具.分段成员(成员,置顶集,归档集)]

    @staticmethod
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
            路径=组['cwd']
            父列=路径列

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
            父路径=主人
            父键=None if 父路径 is None else 路径到键[父路径]
            父子[组['key']]=None if 父键==组['key'] else 父键
        return 父子
