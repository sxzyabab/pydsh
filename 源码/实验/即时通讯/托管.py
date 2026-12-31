'托管会话的活智能体：按已存组合创建或恢复，跟踪活动句柄，并在重置、一次性空闲与停机时拆掉它们'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import threading
if 仅类型检查:
    from ...依赖.cordis import 上下文
lazy from ...基础设施.通用工具 import 重载运算符
lazy from ...工具.线程调度 import 线程调度器,线程调度错误
lazy from .异常 import 即时通讯错误,即时通讯配置错误
lazy from .协议 import 键链

__all__=['智能体宿主']


class 智能体宿主:
    '打开、共享并拆除托管会话的活智能体，每个会话标识一个，按标识串行'

    def __init__(自身,上下文:上下文):
        '监听智能体拆除，摘掉对应句柄'
        自身.上下文=上下文
        自身.锁=threading.RLock()
        自身.句柄表={}
        自身.链=键链()

        def 智能体已拆除(派发对象:object,载荷:dict):
            '智能体被别人的客户端拆掉时，同步摘掉本宿主的句柄'
            with 自身.锁:
                句柄=自身.句柄表.get(载荷['agent']['session']['id'])
                if 句柄 is not None and 句柄['agent'] is 载荷['agent']:
                    del 自身.句柄表[载荷['agent']['session']['id']]

        上下文.监听('agent/disposed',智能体已拆除)

    def 打开(自身,记录:dict)->object:
        '记录对应的活智能体：已持久化就恢复，否则按记录的组合创建。按会话标识串行'
        def 打开体():
            '按会话标识串行的一次打开'
            return 自身.现在打开(记录)
        return 自身.链.运行(记录['sessionId'],打开体)

    def 现在打开(自身,记录:dict)->object:
        '打开的执行体'
        #已有：本宿主还握着活智能体就直接交回
        会话标识=记录['sessionId']
        现存=自身[会话标识]
        if 现存 is not None:
            return 现存
        已有=自身.上下文.agents.获取(会话标识)
        #共享：别的客户端已经在跑，记下句柄但不拆它
        if 已有 is not None:
            #别的客户端（例如网页界面）已经让它在跑：共享它，绝不拆它
            自身.锁.acquire()
            try:
                自身.句柄表[会话标识]={'agent':已有,'handle':None}
            finally:
                自身.锁.release()
            自身.上下文.日志.警告(f'即时通讯会话 {会话标识} 已经在别的客户端里跑着；即时通讯宿主共享那个智能体')
            return 已有
        #新建：持久化里有这份会话就恢复，否则按组合创建
        组合=记录['composition']

        def 设置(智能体上下文:上下文):
            '创建或恢复时的设置：挂预设、套工具限制'
            自身.设置组合(智能体上下文,组合)

        选项={'agentOptions':{'provider':组合['provider'],'model':组合['model']},'setup':设置}
        if 自身.上下文.sessionPersistence.观察(会话标识) is not None:
            句柄=自身.上下文.agents.恢复({
                'agentOptions':选项['agentOptions'],
                'setup':选项['setup'],
                'resumeSessionId':会话标识,
            })
        else:
            句柄=自身.上下文.agents.创建({
                'agentOptions':选项['agentOptions'],
                'setup':选项['setup'],
                'sessionId':会话标识,
                'meta':{'cwd':组合['cwd'],'agentPreset':组合['agentPreset']},
            })
        with 自身.锁:
            自身.句柄表[会话标识]={'agent':句柄.智能体,'handle':句柄}
        return 句柄.智能体

    def 设置组合(自身,智能体上下文:上下文,组合:dict):
        '创建或恢复时的设置：挂组合指定的智能体预设，再套上工具限制'
        预设=自身.上下文.获取服务('agentPresets')
        if 预设 is None:
            raise 即时通讯配置错误('即时通讯会话需要智能体预设注册表')
        预设.挂载(智能体上下文,组合['agentPreset'])
        if 组合.get('restrict') is not None:
            智能体上下文.tools.限制(组合['restrict'])

    @重载运算符('[]')
    def 取活的(自身,会话标识:str)->object:
        '本宿主打开的活智能体；已经不在注册表里就当没有'
        with 自身.锁:
            句柄=自身.句柄表.get(会话标识)
        if 句柄 is None:
            return None
        if 自身.上下文.agents.获取(会话标识) is 句柄['agent']:
            return 句柄['agent']
        return None

    def 拆除(自身,会话标识:str):
        '拆掉一个活智能体（重置与一次性空闲）；没有活智能体是空操作'
        def 操作():
            with 自身.锁:
                句柄=自身.句柄表.pop(会话标识,None)
            if 句柄 is None:
                return
            #拆之前先清空它的耐久排队，否则句柄拆掉之后那些输入再没人认领
            智能体=句柄['agent']
            智能体.inbox.清空()
            句柄值=句柄['handle']
            if 句柄值 is not None:
                句柄值.拆除()
        return 自身.链.运行(会话标识,操作)

    def 空闲后拆除(自身,会话标识:str):
        '一次性会话在第一次空闲之后拆掉；等待在 D4 线程上跑'
        def 等待():
            '轮询这个会话，第一次空闲就拆'
            while True:
                智能体=自身[会话标识]
                if 智能体 is None:
                    return
                if 智能体.状态!='running':
                    try:
                        自身.拆除(会话标识)
                    except 即时通讯错误 as 错误:
                        自身.上下文.日志.警告(f'即时通讯一次性会话 {会话标识} 拆除失败：{错误}')
                    return
                threading.Event().wait(0.5)
        try:
            线程调度器.启动线程('D4',等待,'即时通讯一次性会话空闲等待')
        except 线程调度错误 as 错误:
            自身.上下文.日志.警告(f'即时通讯一次性会话 {会话标识} 无法等待空闲：{错误}')

    def 全部拆除(自身):
        '拆掉全部活智能体（服务停机）'
        with 自身.锁:
            全部=list(自身.句柄表)
        for 会话标识 in 全部:
            自身.拆除(会话标识)
