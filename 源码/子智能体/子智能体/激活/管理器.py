from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from .管理器数据 import 激活宿主, 空释放
lazy from .管理器准入 import 管理器准入面
lazy from .管理器启动 import 管理器启动面
lazy from .管理器投递 import 管理器投递面
lazy from .管理器拆除 import 管理器拆除面
lazy from .激活操作 import 子体锁
lazy from ..描述符.名录 import 兄弟名预留
if 仅类型检查:
    from ....依赖.cordis import 上下文

__all__=['激活宿主','子智能体管理器']

class 子智能体管理器(管理器准入面, 管理器启动面, 管理器投递面, 管理器拆除面):
    '拥有子体启动、消息准入、冷恢复与执行寿命'
    def __init__(自身,上下文:上下文,宿主:激活宿主,最大活跃子体:可调用):
        '在服务的智能体注入上下文里建造管理器'
        #容量、驻留和尚未写入的兄弟名先落在管理器上
        自身._上下文=上下文
        自身._宿主=宿主
        自身._最大活跃子体=最大活跃子体
        自身._驻留={}
        自身._根池键='子智能体管理器.根池'#父内部数据上的激活池键，池的槽不指回父
        自身._物化中=[]
        自身._锁=子体锁()
        自身._名字预留=兄弟名预留()
        自身._关闭中的范围={}
        自身._排空中=False
        自身._空释放=空释放()
        #私有作用域挂句柄；精确根离开注册表后摘掉准入截止
        def 激活所有者(子上下文:上下文):
            '私有作用域，智能体句柄挂在这里'
            自身._所有者上下文=子上下文
        纤程=上下文.启动插件(激活所有者)
        自身._所有者纤程=纤程
        def 智能体已拆除(派发对象:object,载荷:object):
            '精确根离开注册表后关闭其准入截止'
            智能体=载荷['agent'] if isinstance(载荷,dict) and 'agent' in 载荷 else None
            if 智能体 is None:
                return
            自身._关闭中的范围.pop(id(智能体),None)
        上下文.监听('agent/disposed',智能体已拆除)
        #副作用反向执行：先排空已准入子体，再卸私有作用域
        def 寿命():
            '反向拆除：先排空，再卸私有作用域'
            def 卸作用域():
                '卸私有插件'
                if 纤程.拆除 is not None:
                    纤程.拆除()
            def 排空管理器():
                '排空已准入的子体'
                自身.排空()
            yield 卸作用域
            yield 排空管理器
        上下文.副作用(寿命,'subagents.manager()')
