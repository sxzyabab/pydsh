'浏览区的列表体：搜索、扁平与分组三种画法，以及行级的拖动接线'
from __future__ import annotations
from collections.abc import Callable as 可调用
from typing import TYPE_CHECKING as 仅类型检查
import time
from dataclasses import dataclass as 数据类,replace as 替换
from pywebbridge.元素 import button,div
from .树 import (
    未分组键,派生分组,派生组深度,派生扁平,派生检索结果,会话所属组,祖先组键,
)
from .会话行 import 会话行
from .工作区与结果行 import 项目行,检索结果行
from .浏览区基础 import (
    水位基数,
    水位行,
    所需水位,
    一列骨架,
    会话拖顺序,
    拖落点,
    会话拖状态,
)
from .样式_浏览区 import 样式模块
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
        return 会话所属组(快照.有序工作区,快照.主号)

    def 组列(自身,快照:浏览快照)->list:
        '按当前展开表派生的组，附渲染深度。存储没写过的祖先组默认展开'

        def 派生(展开键:list)->list:
            '按给定展开键派生组'
            return 派生分组(快照.列表,快照.有序工作区,快照.行态,快照.状态表,
                {'expandedGroups':展开键,'ungroupedOrder':快照.有序未分组})

        嵌套=快照.分组=='workspace-tree'
        自身.祖先键=祖先组键(派生([]),自身.当前组键(快照),嵌套)
        键=[]
        for 组 in 派生([]):
            已写=快照.展开表.get(组['key'])
            if 已写 is True or (已写 is None and 组['key'] in 自身.祖先键):
                键.append(组['key'])
        return 派生组深度(派生(键),嵌套)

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
            骨架=[] if len(结果['items'])>0 else 一列骨架(2)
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
        行列表=派生扁平(快照.列表,快照.有序扁平,快照.行态,快照.状态表)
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
                需要=所需水位(项['sessions'],快照.主号,自身.揭示号)
                if 需要>水位:
                    水位=需要
                    自身.水位[项['key']]=需要
                可见=水位行(项['sessions'],水位)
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
        行列表=派生扁平(快照.列表,账本顺序,快照.行态,快照.状态表)
        下一=会话拖顺序(账本顺序,行列表,拖,落在)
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
        return 派生检索结果(
            快照.列表,快照.有序工作区,自身.查询已净,快照.归档号,快照.归档筛选,
            快照.状态表,远端,自身.属性['searchResultLimit'])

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
