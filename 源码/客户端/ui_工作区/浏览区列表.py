'浏览区的列表体：搜索、扁平与分组三种画法，以及行级的拖动接线'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import time
lazy from datetime import datetime
lazy from dataclasses import dataclass as 数据类,replace as 替换
lazy from pywebbridge.元素 import button,div,span
lazy from ...工具.工作区路径 import 工作区路径工具
lazy from .树 import 未分组键,浏览树工具
lazy from .会话行 import 会话行
lazy from .工作区与结果行 import 项目行,检索结果行
lazy from .浏览区基础 import (
    水位基数,
    水位自动上限,
    水位切片,
    拖落点,
    会话拖状态,
)
lazy from .样式_浏览区 import 样式模块
if 仅类型检查:
    from pywebbridge import JavaScript对象
    from pywebbridge.元素 import 元素
    from .浏览区基础 import 水位切片
    from .浏览区读规格 import 浏览快照

__all__=[]


@数据类(frozen=True)
class 浏览列表计划:
    '这一轮列表的类名、标签、行、尾部节点、是否空、以及分组节列表'
    类名:str
    标签:str
    行表:list
    尾部节点:list
    空会话:bool
    分组节列表:object


@数据类(frozen=True)
class 浏览组节:
    '一组的组头声明、会话行、缩进深度和水位按钮'
    组头声明:tuple
    会话行表:list
    深度:int
    水位按钮:object


class 浏览区列表:
    '列表体的子组件声明与描述。行按标识占坑，画法由查询与分组决定'

    def 行声明(自身,快照:浏览快照):
        '按查询与分组挑一种画法，产出这一轮的子组件声明。计划留给渲染复用'
        计划=自身.列表计划(快照)
        自身.本轮计划=计划
        if 计划.分组节列表 is None:
            for 项 in 计划.行表:
                yield 项
            return
        for 节 in 计划.分组节列表:
            yield 节.组头声明
            for 项 in 节.会话行表:
                yield 项

    def 列表计划(自身,快照:浏览快照)->浏览列表计划:
        '这一轮列表要的行、组头与水位按钮。子组件与渲染读同一份'
        if 自身.查询已净!='':
            return 自身.检索计划(快照)
        if 快照.分组=='flat':
            return 自身.扁平计划(快照)
        return 自身.分组计划(快照)

    def 当前组键(自身,快照:浏览快照)->object|None:
        '当前主视图会话所在的组。面板打开或没有主会话时是 None'
        if 快照.主号 is None or 快照.面板开 is True:
            return None
        return 浏览树工具.会话所属组(快照.有序工作区,快照.主号)

    def 组列(自身,快照:浏览快照)->list:
        '按当前展开表派生的组，附渲染深度。存储没写过的祖先组默认展开'

        def 派生(展开键:list)->list:
            '按给定展开键派生组'
            列表=快照.列表
            工作区列=快照.有序工作区
            行态=快照.行态
            状态表=快照.状态表
            视图={'expandedGroups':展开键,'ungroupedOrder':快照.有序未分组}
            # 每个工作区只收当前筛选下可见的会话
            归档集=set(行态['archivedSessionIds'])
            置顶集=set(行态['pinnedSessionIds'])
            展开集=set(视图['expandedGroups'])
            当前=浏览树工具.主视图会话号(列表)
            当前组=None if 当前 is None else 浏览树工具.会话所属组(工作区列,当前)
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
                    if not 浏览树工具.会话可见(摘要,当前,归档集,归档筛选):
                        continue
                    成员.append(摘要)
                if 归档筛选=='only' and len(成员)==0:
                    continue
                原文=工作区.get('createdAt')
                if type(原文) is not str or 原文=='':
                    创建时刻=None
                else:
                    try:
                        创建时刻=datetime.fromisoformat(原文.replace('Z','+00:00')).timestamp()*1000
                    except ValueError:
                        创建时刻=None
                组列.append({
                    'key':工作区['workspaceId'],
                    'workspaceId':工作区['workspaceId'],
                    'cwd':工作区['path'],
                    'createdAt':创建时刻,
                    'label':工作区['title'],
                    'sessions':成员,
                })
            # 没进任何工作区的放进未分组
            散落=[]
            for 标识 in 列表['ids']:
                摘要=列表['byId'].get(标识)
                if 摘要 is None or 标识 in 已入账:
                    continue
                if not 浏览树工具.会话可见(摘要,当前,归档集,归档筛选):
                    continue
                散落.append(摘要)
            if len(散落)>0:
                按号={会话['id']:会话 for 会话 in 散落}
                散落号列=[会话['id'] for 会话 in 散落]
                未分组顺序=视图.get('ungroupedOrder')
                if 未分组顺序 is None:
                    号列=浏览树工具.按近因排序(散落号列,列表['byId'])
                else:
                    号列=浏览树工具.合并手动顺序(散落号列,未分组顺序,列表['byId'])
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
                    for 会话 in 浏览树工具.分段成员(组['sessions'],置顶集,归档集):
                        行.append(浏览树工具.会话节点(会话,列表,状态表,置顶集,归档集))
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

        嵌套=快照.分组=='workspace-tree'
        当前组键=自身.当前组键(快照)
        空展开组列=派生([])
        if 当前组键 is None:
            自身.祖先键=set()
        else:
            父子=浏览树工具.建父子表(空展开组列,嵌套)
            祖先=set()
            键走=父子.get(当前组键)
            while 键走 is not None and 键走 not in 祖先:
                祖先.add(键走)
                键走=父子.get(键走)
            自身.祖先键=祖先
        键=[]
        for 组 in 派生([]):
            已写=快照.展开表.get(组['key'])
            if 已写 is True or (已写 is None and 组['key'] in 自身.祖先键):
                键.append(组['key'])
        深度组列=派生(键)
        父子=浏览树工具.建父子表(深度组列,嵌套)
        子映射={}
        顶层=[]
        for 组 in 深度组列:
            父=父子.get(组['key'])
            if 父 is None:
                顶层.append(组)
            else:
                子映射.setdefault(父,[]).append(组)
        深度结果=[]

        def 走(组:dict,深度:int):
            '先父后子，只走展开了的父'
            深度结果.append((组,深度))
            if 组['expanded'] is not True:
                return
            for 子组 in 子映射.get(组['key'],[]):
                走(子组,深度+1)

        for 组 in 顶层:
            走(组,0)
        return 深度结果

    def 检索计划(自身,快照:浏览快照)->浏览列表计划:
        '搜索结果：命中行、加载骨架、无匹配与收窄提示合成一条列表计划'
        结果=自身.检索结果(快照)
        行=[('检索:'+项['id'],检索结果行,{
            'result':项,
            'currentId':快照.主号,
            'onOpen':自身.打开搜索结果,
            'onUnarchive':自身.属性['unarchiveSession'],
        }) for 项 in 结果['items']]
        状态=自身.远端.get('status')
        尾=[]
        if 状态=='loading':
            if len(结果['items'])>0:
                骨架=[]
            else:
                骨架=[]
                序号=0
                while 序号<2:
                    骨架.append(div({'class':'skeletonRow','data-dsh-css':样式模块,'aria-hidden':'true'},
                        span({'data-dsh-css':样式模块,'class':'skeletonDot'}),
                        span({'data-dsh-css':样式模块,'class':'skeletonBars'},
                            span({'data-dsh-css':样式模块,'class':'skeletonBar'}),
                            span({'data-dsh-css':样式模块,'class':'skeletonBar skeletonBarWide'}),
                        ),
                    ))
                    序号=序号+1
            尾.append(div({'role':'status','aria-label':'正在搜索会话历史…'},*骨架))
        if 状态!='loading' and len(结果['items'])==0:
            尾.append(div({'class':'empty','data-dsh-css':样式模块},'无匹配会话'))
        if 结果['hasMore']:
            尾.append(div({'class':'searchStatus','data-dsh-css':样式模块},
                f"仅显示前 {自身.属性['searchResultLimit']} 条结果，请缩小搜索范围。"))
        return 浏览列表计划(类名='list searchTree',标签='搜索结果',行表=行,尾部节点=尾,
            空会话=False,分组节列表=None)

    def 扁平计划(自身,快照:浏览快照)->浏览列表计划:
        '单列表体'
        行列表=浏览树工具.派生扁平(快照.列表,快照.有序扁平,快照.行态,快照.状态表)
        行=[('会话:'+行['id'],会话行,
            自身.会话行份额(快照,行,未分组键,快照.有序扁平)) for 行 in 行列表]
        return 浏览列表计划(类名='list flatList',标签='会话',行表=行,尾部节点=[],
            空会话=len(行列表)==0,分组节列表=None)

    def 分组计划(自身,快照:浏览快照)->浏览列表计划:
        '按工作区或工作区树。组头在前，展开的组后面跟会话行与水位按钮'
        # 组头带上展开、新建和改名删除
        组列=自身.组列(快照)
        组=[]
        for 项,深度 in 组列:
            头=('组:'+str(项['key']),项目行,{
                'group':项,
                'containsCurrentDescendant':项['key'] in 自身.祖先键,
                'newShortcut':快照.新建快捷,
                'onToggle':自身.组切换(项['key'],项['expanded']),
                'onCreate':自身.组内新建(项['workspaceId'],项['key']),
                'actions':None if 项['workspaceId'] is None else {
                    'rename':自身.请求工作区动作(项['workspaceId'],'rename'),
                    'delete':自身.请求工作区动作(项['workspaceId'],'delete'),
                },
            })
            # 展开后把水位以内的会话接上，多的给按钮
            行=[]
            水位钮=None
            if 项['expanded'] is True:
                水位=自身.水位.get(项['key'],水位基数)
                会话列=项['sessions']
                下标=0
                需要=0
                for 会话 in 会话列:
                    if 会话.get('blank') is True:
                        continue
                    下标=下标+1
                    注目=下标<=水位自动上限 and (
                        会话['running'] or 会话['runningSubagentCount']>0
                        or 会话.get('pendingInteraction') is not None
                        or 会话['completed'] or 会话['id']==快照.主号
                    )
                    if 注目 or 会话['id']==自身.揭示号:
                        需要=下标
                if 需要>水位:
                    水位=需要
                    自身.水位[项['key']]=需要
                计数=0
                可见行=[]
                for 会话 in 会话列:
                    if 会话.get('blank') is True:
                        可见行.append(会话)
                        continue
                    计数=计数+1
                    if 计数<=水位:
                        可见行.append(会话)
                可见=水位切片(可见行=可见行,隐藏数=len(会话列)-len(可见行))
                for 行项 in 可见.可见行:
                    行.append(('会话:'+行项['id'],会话行,自身.会话行份额(
                        快照,行项,项['key'],快照.活动顺序.get(项['key'],[]))))
                if 可见.隐藏数>0:
                    水位钮=自身.水位按钮(项['key'],水位,可见)
            组.append(浏览组节(组头声明=头,会话行表=行,深度=深度,水位按钮=水位钮))
        return 浏览列表计划(类名='list',标签='会话',行表=[],
            尾部节点=[],空会话=len(组列)==0,分组节列表=组)

    def 会话行份额(自身,快照:浏览快照,行:dict,组键:object,账本顺序:list)->dict:
        '一条会话行的整份份额。拖放只在同一组同一置顶段里成立'
        # 同组且同为置顶或非置顶才接受拖动
        拖=自身.会话拖
        同组=拖 is not None and 拖.账本键==组键
        兼容=同组 and 拖.置顶==行['pinned']

        def 半(值:str)->str:
            '空白行只能插在下面'
            return 'after' if 行['blank'] else 值

        # 经过时改插入线，放下或结束时提交顺序
        def 开始():
            '开始拖这一行'
            自身.会话已放=False
            自身.会话拖=会话拖状态(账本键=组键,会话标识=行['id'],
                置顶=行['pinned'],落点=None)

        def 经过(哪半:str):
            '更新插入线'
            if 自身.会话拖 is None:
                return
            自身.会话拖=替换(自身.会话拖,落点=拖落点(标识=行['id'],半边=半(哪半)))
            自身.刷新()

        def 放下(哪半:str):
            '提交顺序'
            if 自身.会话拖 is not None:
                自身.提交会话拖(
                    自身.会话拖,拖落点(标识=行['id'],半边=半(哪半)),账本顺序,快照)

        def 结束():
            '在最后的线上提交，或取消'
            if 自身.会话拖 is not None and 自身.会话拖.落点 is not None:
                自身.提交会话拖(自身.会话拖,自身.会话拖.落点,账本顺序,快照)
            else:
                自身.会话拖=None
                自身.刷新()
            自身.会话已放=False

        标记=None
        if 同组 and 拖.落点 is not None and 拖.落点.标识==行['id']:
            标记=拖.落点.半边
        return {
            'node':行,'currentId':快照.主号,'now':int(time.time()*1000),
            'onOpen':自身.属性['open'],
            'onRenameRequest':自身.属性['requestSessionRename'],
            'renderSlot':自身.属性['renderSlot'],
            'drag':{'start':开始,'active':兼容,'marker':标记,
                'hover':经过,'drop':放下,'end':结束},
        }

    def 提交会话拖(自身,拖:会话拖状态,落在:拖落点,账本顺序:list,快照:浏览快照):
        '写入手动顺序。藏着的成员仍留在账本里'
        if 自身.会话已放:
            return
        自身.会话已放=True
        自身.会话拖=None
        行列表=浏览树工具.派生扁平(快照.列表,账本顺序,快照.行态,快照.状态表)
        顺序=账本顺序
        源=None
        目标=None
        for 行 in 行列表:
            if 行['id']==拖.会话标识:
                源=行
            if 行['id']==落在.标识:
                目标=行
        if 源 is None or 目标 is None or 源['blank'] is True:
            下一=None
        elif 源['pinned']!=拖.置顶 or 目标['pinned']!=拖.置顶:
            下一=None
        elif 源['id']==目标['id'] or 源['id'] not in 顺序 or 目标['id'] not in 顺序:
            下一=None
        else:
            段=[行 for 行 in 行列表 if 行['pinned']==拖.置顶]
            源下标=None
            for 序,行 in enumerate(段):
                if 行['id']==源['id']:
                    源下标=序
                    break
            if 源下标 is None:
                下一=None
            else:
                去掉=[行 for 行 in 段 if 行['id']!=源['id']]
                插入=None
                for 序,行 in enumerate(去掉):
                    if 行['id']==目标['id']:
                        插入=序+(1 if 落在.半边=='after' else 0)
                        break
                if 插入 is None or 插入==源下标:
                    下一=None
                else:
                    下一=[标识 for 标识 in 顺序 if 标识!=源['id']]
                    目标下标=下一.index(目标['id'])
                    下一.insert(目标下标+(1 if 落在.半边=='after' else 0),源['id'])
        if 下一 is not None:
            自身.属性['存储'].设会话顺序(拖.账本键,下一,快照.活动顺序)
        自身.刷新()

    def 组切换(自身,分组键:object,已展开:bool)->可调用:
        '展开或收起，收起时丢掉这一组抬高的水位'
        def 点击_组头(_事件:JavaScript对象|None=None):
            '写存储'
            if 已展开:
                自身.水位.pop(分组键,None)
            自身.属性['存储'].设分组展开(分组键,not 已展开)
            自身.刷新()
        return 点击_组头

    def 组内新建(自身,工作区号:object,分组键:object)->可调用:
        '先展开再在这个工作区里新建'
        def 点击_新建(_事件:JavaScript对象|None=None):
            '写存储并新建会话'
            if 工作区号 is None:
                return
            自身.属性['存储'].设分组展开(分组键,True)
            自身.属性['startSession'](工作区号)
        return 点击_新建

    def 请求工作区动作(自身,工作区号:object,动作:str)->可调用:
        '把改名或删除交给浮层里的对话框'
        def 点击_工作区动作(_事件:JavaScript对象|None=None):
            '交给对话框'
            自身.属性['requestWorkspaceAction'](工作区号,动作)
        return 点击_工作区动作

    def 检索结果(自身,快照:浏览快照)->dict:
        '本地命中加上宿主内容页'
        远端=自身.远端
        if 远端.get('query')!=自身.查询已净:
            远端={'query':自身.查询已净,'status':'loading','items':[],'hasMore':False}
            自身.远端=远端
        列表=快照.列表
        工作区列=快照.有序工作区
        查询=自身.查询已净
        归档号列=快照.归档号
        归档筛选=快照.归档筛选
        状态表=快照.状态表
        内容=远端
        上限=自身.属性['searchResultLimit']
        # 空词直接没有结果
        词=查询.strip().lower()
        if 词=='':
            return {'items':[],'hasMore':False}
        # 先对上工作区名，再收标题或目录里的本地命中
        归档集=set(归档号列)
        当前=浏览树工具.主视图会话号(列表)
        工作区名={}
        for 工作区 in 工作区列:
            for 会话号 in 工作区['sessionIds']:
                if 会话号 not in 工作区名:
                    工作区名[会话号]=工作区['title']

        def 标签(摘要:dict)->str:
            '工作区标题，没有就用目录末段'
            已有=工作区名.get(摘要['id'])
            if 已有 is not None:
                return 已有
            目录=摘要.get('cwd')
            if 目录 is None or 目录=='':
                return ''
            末段=工作区路径工具.工作区标题自(目录)
            return 末段 if 末段!='' else 目录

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
            if not 浏览树工具.会话可见(摘要,当前,归档集,归档筛选):
                continue
            if 词 in 浏览树工具.会话标题(摘要).lower() or 词 in 标签(摘要).lower():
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

        for 标识 in 浏览树工具.按近因排序(list(本地表),列表['byId']):
            放入(本地表[标识])
        for 项 in 内容项列:
            摘要=列表['byId'].get(项['sessionId'])
            if 摘要 is None or 摘要.get('blank'):
                continue
            if 浏览树工具.会话可见(摘要,当前,归档集,归档筛选):
                放入(摘要)
        条目=[]
        for 摘要 in 有序[:上限]:
            行=浏览树工具.会话节点(摘要,列表,状态表,set(),归档集)
            行['workspace']=标签(摘要)
            命中=内容表.get(摘要['id'])
            if 命中 is not None:
                行['snippet']=命中.get('snippet')
            条目.append(行)
        return {
            'items':条目,
            'hasMore':内容.get('hasMore') is True or len(有序)>上限,
        }

    def 列表描述(自身,快照:浏览快照)->元素:
        '按列表计划拼这一轮的列表节点。行与组头只取坑，不碰子组件根'
        # 没有组节时排空态、行坑和尾部
        计划=自身.本轮计划
        子=[]
        if 计划.分组节列表 is None:
            if 计划.空会话:
                空坑=自身.取坑('空会话')
                if 空坑 is not None:
                    子.append(空坑)
            for 标识,_类,_份额 in 计划.行表:
                坑=自身.取坑(标识)
                if 坑 is not None:
                    子.append(坑)
            子.extend(计划.尾部节点)
        # 有组节时每节带头、会话和水位，缩进看深度
        else:
            if 计划.空会话:
                空坑=自身.取坑('空会话')
                if 空坑 is not None:
                    子.append(空坑)
            for 节 in 计划.分组节列表:
                节子=[]
                头坑=自身.取坑(节.组头声明[0])
                if 头坑 is not None:
                    节子.append(头坑)
                for 标识,_类,_份额 in 节.会话行表:
                    坑=自身.取坑(标识)
                    if 坑 is not None:
                        节子.append(坑)
                if 节.水位按钮 is not None:
                    节子.append(节.水位按钮)
                子.append(div({
                    'class':'groupSection','data-dsh-css':样式模块,
                },*节子,样式={'--dsh-workspace-indent':str(节.深度*12)+'px'}))
        return div({
            'class':计划.类名,'data-dsh-css':样式模块,
            'role':'tree','aria-label':计划.标签,
        },*子)

    def 水位按钮(自身,分组键:object,水位:int|float,可见:水位切片)->元素:
        '再露一批，或收回自动水位以上的'
        展开完=可见.隐藏数==0

        def 点击_水位按钮(_事件:JavaScript对象|None=None):
            '抬一档或收回'
            if 展开完:
                自身.水位.pop(分组键,None)
            else:
                自身.水位[分组键]=(
                    float('inf') if 可见.隐藏数<=水位基数 else 水位+水位基数)
            自身.刷新()

        return button({
            'type':'button','class':'sessionOverflowButton',
            'data-dsh-css':样式模块,'data-row-key':'overflow:'+str(分组键),
            'aria-expanded':'true' if 展开完 else 'false',
            '被点击时':点击_水位按钮,
        },'收起' if 展开完 else f"展开其余 {可见.隐藏数} 个会话")
