'右侧栏里的变更请求标签页'
from __future__ import annotations
lazy from pywebbridge.元素 import div
lazy from ....客户端.ui_基础界面组件 import 组件
lazy from ..会话与工作树.状态 import 判断需要处理,查找当前变更请求,选取默认展开
lazy from ..会话与工作树.来源 import 面板变了
lazy from ..会话与工作树.刷新标记 import 刷新标记
lazy from ..会话与工作树.本地变更卡片 import 本地变更卡片
lazy from .代码托管页公共 import 所有样式,样式模块,空标题段
lazy from .检出 import 生成检出标签
lazy from .代码托管页主体 import 代码托管页主体
lazy from .代码托管页检出 import 代码托管页检出
lazy from .代码托管页列表 import 代码托管页列表

__all__=['代码托管页']


class 代码托管页(代码托管页主体,代码托管页检出,代码托管页列表,组件):
    '检出一行、本地变更，以及这个会话的变更请求'
    __样式表__=所有样式
    需要页面能力=True#复制路径要用剪贴板
    必需份额=('面板','宿主')
    __监听事件__=(面板变了,)#任一会话的面板流换了就刷新，读的是自己这一份快照

    def __init__(自身,属性:dict|None=None,**关键字参数:object):
        '只记份额与用户展开、正在刷新两份本地状态'
        合并=dict(属性 or {})
        合并.update(关键字参数)
        super().__init__(合并)
        自身.用户展开=None
        自身.正在刷新=False

    def 取快照(自身)->object:
        '这一轮的面板快照'
        return 自身.属性['面板'].读快照()

    def 取状态(自身)->dict|None:
        '快照里的状态。还没到就是 None'
        快照=自身.取快照()
        if not isinstance(快照,dict):
            return None
        状态=快照.get('state')
        return 状态 if isinstance(状态,dict) else None

    def 取家目录(自身)->object:
        '宿主给的家目录，只参与检出标签'
        宿主=自身.属性['宿主']
        if isinstance(宿主,dict):
            return 宿主.get('home')
        return None

    def 取条目表(自身)->list:
        '这一轮的变更请求条目'
        状态=自身.取状态()
        if 状态 is None:
            return []
        return 状态.get('changeRequests') or []

    def 取检出标签(自身)->dict|None:
        '成功检查之后才有标签'
        状态=自身.取状态()
        if 状态 is None:
            return None
        return 生成检出标签(状态,自身.取家目录(),None)

    def 展开集(自身,条目表:list)->set:
        '用户动过之后以用户的选择为准'
        if 自身.用户展开 is not None:
            return 自身.用户展开
        return 选取默认展开(条目表)

    def 记展开(自身,网址:object,要展开:bool):
        '记下用户对这一条的展开或收起'
        if 自身.用户展开 is None:
            自身.用户展开=set()
        if 要展开:
            自身.用户展开.add(网址)
        else:
            自身.用户展开.discard(网址)

    def 要本地(自身,状态:dict)->bool:
        '有本地变更且没有以当前分支为头的打开变更请求'
        return (isinstance(状态.get('local'),dict)
            and len(状态['local'].get('files') or [])>0
            and 查找当前变更请求(状态) is None)

    def 子组件(自身)->tuple:
        '标记、卡片和本地变更卡片'
        状态=自身.取状态()
        if 状态 is None:
            return ()
        条目表=状态.get('changeRequests') or []
        项=[('标记',刷新标记,{'turning':自身.正在刷新})]
        项.extend(自身.列表子组件(条目表))
        if 自身.要本地(状态):
            项.append(('本地',本地变更卡片,{
                't':自身.属性.get('t'),
                'local':状态['local'],
                'sessionId':自身.属性.get('sessionId'),
                'repository':状态.get('repository'),
                'createChangeRequest':自身.属性.get('createChangeRequest'),
                'openChanges':自身.属性.get('openChanges'),
            }))
        return tuple(项)

    def 渲染(自身)->object:
        '还没有状态时居中等待。有状态时按检出、横幅、节头、本地、列表排'
        属性=自身.属性
        报=属性.get('reportVisible')
        if callable(报):
            报(属性.get('visibility')!='hidden')
        表={'class':'root','data-dsh-css':样式模块}
        #有需要处理的条目就给整页打上注意
        for 条目 in 自身.取条目表():
            if 判断需要处理(条目):
                表['data-attention']=''
                break
        快照=自身.取快照()
        状态=自身.取状态()
        if 状态 is None:
            return div(表,自身.居中描述(isinstance(快照,dict) and 快照.get('disconnected') is True))
        条目表=状态.get('changeRequests') or []
        子=[]
        #没有检出标签时，不是仓库和读失败各写一句
        标签=自身.取检出标签()
        if 标签 is not None:
            子.append(自身.检出描述(标签))
        else:
            检出态=(状态.get('checkout') or {}).get('state')
            if 检出态=='none':
                子.append(空标题段('当前目录不是 Git 仓库'))
            elif 检出态=='failed':
                子.append(空标题段('无法读取 Git 信息'))
        横幅=自身.横幅描述(状态)
        if 横幅 is not None:
            子.append(横幅)
        子.append(自身.节头描述(条目表))
        if 自身.要本地(状态):
            本地坑=自身.取坑('本地')
            if 本地坑 is not None:
                子.append(本地坑)
        子.append(自身.列表描述(条目表))
        return div(表,*子)
