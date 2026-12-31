'委派出去的工作者不能改共享任务树。归属只看工具定义是不是这一份'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from json import dumps as 编码
lazy from ....内核.作用域 import 上下文作用域标签,作用域父链
lazy from ..异常 import 时间线错误
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...内核.工具 import 工具执行
    from ...内核.作用域 import 作用域载体
    from ..存储.存储 import 时间线存储

__all__=['计划工具','委派工具']

计划工具=(
    'timeline_tree','timeline_tasks','timeline_pull','timeline_read','timeline_reply',
)


class 委派工具:
    '委派工作者的计划工具归属、蒙面与上下文说明'
    @staticmethod
    def 是工作者(智能体:object)->bool:
        '会话祖先也会描述用户分叉。只有 origin 才是委派'
        if 智能体 is None:
            return False
        return 智能体.session.header.get('origin')=='subagent'

    @staticmethod
    def 计划归属(上下文:上下文)->可调用:
        '外层安装不能再管一个已经有自己计划工具的作用域'
        定义=上下文.tools.获取('timeline_tree',上下文作用域标签.读取(上下文))
        if 定义 is None:
            raise 时间线错误('时间线必须先登记计划工具')

        def 拥有(智能体:object)->bool:
            '工作者看父作用域上的工具，管理者看自己看见的那一份'
            if not 委派工具.是工作者(智能体):
                return 上下文.tools.获取('timeline_tree',智能体) is 定义
            父=作用域父链.获取作用域父(智能体)
            while True:
                继承=上下文.tools.获取('timeline_tree',父)
                if 继承 is not None or 父 is None:
                    return 继承 is 定义
                父=作用域父链.获取作用域父(父)

        return 拥有

    @staticmethod
    def 委派上下文(上下文:上下文,智能体:object,存储:时间线存储)->str:
        '只读已经加载的祖先。标识是引用，不是跨会话的能力'
        父=智能体.session.header.get('parentSession')
        if 父 is None:
            return 'Report assigned work to the delegating agent.'
        见过={智能体.session.id}
        所有者=上下文.sessions.获取(父)
        while 所有者 is not None and 所有者.header.get('origin')=='subagent':
            if 所有者.id in 见过:
                return 'Report assigned work to parent '+父+'.'
            见过.add(所有者.id)
            下一=所有者.header.get('parentSession')
            所有者=None if 下一 is None else 上下文.sessions.获取(下一)
        视图=None
        if 所有者 is not None and 存储.可用(所有者):
            视图=存储.状态于(所有者)['view']
        树=None
        if 视图 is not None:
            for 项 in 视图['trees']:
                if 项['id']==视图['activeTreeId']:
                    树=项
                    break
        文本='Timeline delegation: parent '+父
        if 所有者 is not None:
            文本+='; plan owner '+所有者.id
        if 树 is not None:
            文本+='; current tree '+树['id']+': '+编码(树['title'],ensure_ascii=False)
        文本+=(
            '. These are references, not assignments. Use the tree/task IDs in '
            'the latest assignment message; report missing IDs to the parent.'
        )
        return 文本

    @staticmethod
    def 安装委派(上下文:上下文,拥有:可调用):
        '工作者向父级汇报。只有管理者能用会话里的时间线工具'
        面具={}

        def 挂上(智能体:object):
            '已经蒙过的不重复蒙'
            if not 委派工具.是工作者(智能体) or not 拥有(智能体) or 智能体 in 面具:
                return
            面具[智能体]=智能体.ctx.tools.限制({'deny':计划工具})

        def 创建(派发对象:作用域载体,载荷:dict):
            '新智能体如果是工作者就蒙上计划工具'
            挂上(载荷['agent'])

        def 拆除(派发对象:作用域载体,载荷:dict):
            '智能体走了就摘掉面具'
            智能体=载荷['agent']
            卸下=面具.pop(智能体,None)
            if 卸下 is not None:
                卸下()

        上下文.监听('agent/created',创建,{'全局':True})
        上下文.监听('agent/disposed',拆除,{'全局':True})

        def 清面具()->可调用:
            '插件卸下时摘掉全部门具'
            def 拆除面具():
                '逐个调用限制器的拆除'
                for 卸下 in list(面具.values()):
                    卸下()
                面具.clear()
            return 拆除面具

        上下文.副作用(清面具,'timeline: delegated planning masks')

        def 守卫(执行:工具执行)->dict|None:
            '显式的本作用域覆盖也拒绝。工作者去找父级'
            if 执行.智能体 is None or not 委派工具.是工作者(执行.智能体):
                return None
            if not 拥有(执行.智能体) or 执行.工具名 not in 计划工具:
                return None
            return {
                'reason':(
                    'The delegating agent owns the shared task tree. Report '
                    'assigned IDs, progress, blockers, and results to your parent instead.'
                ),
                'info':{'name':'TimelineError','code':'TIMELINE_TOOL_UNAVAILABLE'},
            }

        上下文.tools.守卫(守卫)
        for 智能体 in 上下文.agents.列出():
            挂上(智能体)
