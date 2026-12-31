'''一页的渲染入口：连接、初始化、画根槽、子组件各自安放进自己的坑。

四步一条直线：

一 连接进来：备齐这一页的现场。
二 初始化必要数据：登记页面、跑装备钩子、挂输入模态。
三 渲染槽位系统：root 槽一次画完骨架。
四 骨架里的子组件由第三步安放，各自占一个坑；每个条目独立隔离，崩了只坏那一格。

渲染是原子的：算完描述立即生效，没有中间态，也没有队列与脏标记。
'''
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from pywebbridge.元素 import div#整页故障面的标签
lazy from pywebbridge.异常 import 桥接服务异常#连接断开要整页销毁
lazy from ..ui_基础界面组件 import 组件,输入模态工具#描述式组件；页面挂上后才听指针和按键
lazy from ..ui_入口 import 登记页面,注销页面,页面装备时执行,进入挂载,退出挂载#页级登记与装配期
lazy from ..样式工具 import 页面会话#这一页的窗口、文档与样式册
lazy from .异常 import 槽组装错误#容器没有页面
lazy from .登记表 import 槽登记表#槽登记服务
lazy from .出口 import 根包裹#根包裹
lazy from .子槽 import 槽内容渲染工具#根条目渲染
lazy from .页面节点 import 故障面,页面节点工具
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ..ui_入口 import 页面
    from .出口 import 槽位包裹
    from .渲染会话 import 渲染会话
    from .登记表 import 槽位只读面

__all__=[
    '页面节点工具','挂载工具',
    '槽渲染器','渲染器界面插件',
]


class 挂载工具:
    '一页的挂载流程：页面钩子、四步装配与卸载器'
    @staticmethod
    def 落地并收集(结果:object)->list:
        '槽位结果收成节点列表。组件收它的坑，元素描述原样收'
        if 结果 is None:
            return []
        if type(结果) in (list,tuple):
            节点列=[]
            for 项 in 结果:
                节点列.extend(挂载工具.落地并收集(项))
            return 节点列
        if isinstance(结果,组件):
            坑=结果.坑
            return [] if 坑 == None else [坑]
        if getattr(type(结果),'元素标识',None) is not None:
            return [结果]
        return 页面节点工具.收集节点(结果)

    @staticmethod
    def 挂接上页面(上下文:上下文,函数:可调用,标签:str='页面登记')->可调用:
        '把一条页面装备钩子挂到调用方插件上。插件卸载时自动退订'
        def 寿命()->可调用:
            '登记钩子，交出的退订器由这份副作用收下'
            return 页面装备时执行(函数)
        return 上下文.副作用(寿命,标签)

    @staticmethod
    def 直接挂载(容器:object,渲染会话:渲染会话,页面:页面)->可调用:
        '''一页的渲染流程。四步走完就交给页面入口，中间没有别的阶段。

        单条装备钩子失败只记日志，页面继续；连接断开整页销毁。'''
        if 页面 is None:#调用方没给页面
            raise 槽组装错误('容器没有页面')#挂载不能开始
        上下文=渲染会话.上下文
        渲染会话.页面=页面#这一页此后只认这个对象
        页面.渲染会话=渲染会话
        页面.日志=上下文.日志
        if 页面.页面会话 is None:#入口没带才在这里建，首页那份不被覆盖
            页面.页面会话=页面会话(页面.窗口)#一页一份，样式与建根都读它
        页面.页面会话.上下文=上下文#组件的事件登记落在这棵树的监听见上
        渲染会话.页面会话=页面.页面会话
        页面.卸模态=输入模态工具.挂上(页面.窗口)#输入模态跟着这一页
        令牌=进入挂载(页面)#装配期间的发起页
        节点=None#根节点。骨架画不出来时是故障面
        try:
            登记页面(页面)#装备钩子在这里跑，存储靠它读回持久化
            try:
                节点=上下文.slots.renderSlot('root',渲染会话)#画整个槽位系统
                容器.追加子节点(节点)#骨架进页面
            except 桥接服务异常:#传输真的断了，节点全失效
                raise
            except Exception as 错误:#骨架画不出来：这一页本来没有别的内容，只能整页故障面
                上下文.日志.错误('ui-renderer: 页面挂载失败',错误)
                for 半成品 in list(渲染会话.在册):#还没交付的包裹全是半成品
                    try:
                        半成品.拆除()
                    except Exception as 拆除错误:
                        上下文.日志.警告('ui-renderer: 半成品包裹拆除失败',拆除错误)
                节点=故障面.建(渲染会话,div,
                    '界面没能启动','页面在装配阶段出错，连接仍然可用。修复后刷新页面即可。',
                    'boot',故障面.完整错误文本(错误),整页=True)
                容器.追加子节点(节点)
        except 桥接服务异常:#传输断了，这一页作废
            渲染会话.销毁全部()
            try:#连接已断，卸模态自己也会失败
                页面.卸模态()
            except 桥接服务异常:
                pass
            页面.卸模态=None
            注销页面(页面)#失败的一页不能让后来者当成当前页
            raise
        finally:#装配结束，恢复上一层
            退出挂载(令牌)

        def 卸载():
            '只拆这一页：摘根包裹、卸模态、注销页面。重复调用是空操作'
            if 页面.已拆:
                return
            页面.已拆=True
            try:
                if not 渲染会话.已死:
                    包裹=渲染会话.读节点包裹(节点)#先拿住，拆除会忘掉节点
                    if 节点 is not None and getattr(节点,'parentNode',None) is not None:
                        节点.remove()#还挂在容器里才摘
                    if 包裹 is not None:
                        包裹.拆除()#退订、拆子节点、放掉这一棵根留下的宿主
                try:
                    模态=页面.卸模态
                    页面.卸模态=None
                    if callable(模态):
                        模态()
                except 桥接服务异常:#页面已死，监听随连接消失
                    pass
            finally:
                注销页面(页面)#这一页没了，别让后来者拿到它
        return 卸载


class 槽渲染器:
    '安装进槽登记表的渲染器。只做一次根渲染，宿主留到这一棵根拆除'
    def renderRoot(自身,宿主:槽位只读面,份额:object,渲染会话:渲染会话)->object|None:
        '''记下宿主，实例化根包裹并返回它的盒。失败时把宿主与根包裹恢复。

        会话子槽的会话标识由各自的 SessionProvider 给；没有提供者时
        严格会话槽响亮失败并只坏那一格。'''
        拥有方=份额 if isinstance(份额,dict) else {}

        def 渲条目(条目:object,包裹:槽位包裹)->object|None:
            '画根条目本身，包裹就是这一棵根包裹'
            return 槽内容渲染工具.渲染条目(
                渲染会话,包裹,'root',条目,'root',None,{'props':{}},拥有方,0)

        包裹=根包裹(渲染会话,渲条目)#先不画
        渲染会话.根包裹=包裹
        上一宿主=渲染会话.宿主
        渲染会话.宿主=宿主#宿主留到根拆除
        try:
            return 包裹.建()#页面节点
        except Exception:#装配失败
            渲染会话.宿主=上一宿主
            渲染会话.根包裹=None
            raise#继续抛


class 渲染器界面插件:
    '安装槽位渲染器，并交出挂载面'
    依赖=[]#没有要等别的插件提供的东西

    def __init__(自身,上下文:上下文,配置值:object=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        '装渲染器，再把挂载面交给这一棵树'
        上下文=自身.上下文
        登记表实例=槽登记表(上下文)#登记服务
        登记表实例.install(槽渲染器())#装上包裹渲染

        def 挂载(容器:object,渲染会话:渲染会话,页面:页面)->可调用:
            '挂上应用。会话与页面都由调用方给出，这里不新建'
            return 挂载工具.直接挂载(容器,渲染会话,页面)#卸载函数
        上下文.反射.提供服务('uiRenderer',{'mount':挂载})#挂载面

default=渲染器界面插件
