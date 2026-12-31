'工作区变更。创建和重命名串行，避免检查之后、写入之前被另一路插进来'
from __future__ import annotations
lazy import threading
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ....工作区.工作区 import (
    工作区移动无效错误,
    工作区未知会话错误,
    工作区顺序无效错误,
    工作区活动会话错误,
    工作区已归档会话钉住错误,
)
lazy from ..异常 import 远程错误,工作区失败工具
lazy from .提要 import 工作区投影工具,工作区视图
if 仅类型检查:
    from ....依赖.cordis import 上下文

__all__=['工作区命令']


class 工作区命令:
    '对权威注册表执行工作区变更'

    def __init__(自身,上下文:上下文):
        '记下注册表所在的上下文'
        自身.ctx=上下文
        自身.操作锁=threading.Lock()#创建与重命名串行

    def 创建(自身,请求:dict)->tuple:
        '在已有目录上创建或幂等解析工作区。请求含 path'

        def 操作()->tuple:
            '解析已有路径，没有则创建'
            路径=请求['path']
            #注册表或系统拒绝都折成 workspace/invalid-path
            try:
                路径上的工作区=自身.ctx.workspaceRegistry.按路径解析(路径)
                if 路径上的工作区 is not None:
                    return 工作区投影工具.投影工作区(路径上的工作区),False
                工作区=自身.ctx.workspaceRegistry.创建(路径)
                return 工作区投影工具.投影工作区(工作区),True
            except Exception as 错误:
                raise 远程错误(
                    'workspace/invalid-path',
                    f'无法在“{路径}”创建工作区：{工作区失败工具.读取错误消息(错误)}',
                    {'path':路径},
                    原因=错误,
                )

        return 自身.入队(操作)

    def 改名(自身,请求:dict)->工作区视图:
        '把工作区改成不重复的非空白标题。请求含 workspaceId 与 title'
        标题=str(请求['title']).strip()
        if 标题=='':
            raise 远程错误('gateway/bad-request','工作区改名需要一个非空标题',{})

        def 操作()->工作区视图:
            '占住标题后再写'
            工作区=自身.要求工作区(请求['workspaceId'])
            if 标题!=工作区.标题:
                for 候选 in 自身.ctx.workspaceRegistry.列出():#查重
                    if 候选.标识!=工作区.标识 and 候选.标题==标题:
                        raise 远程错误(
                            'workspace/name-conflict',
                            '工作区名称“'+标题+'”已被占用',
                            {'name':标题},
                        )
                工作区.设标题(标题)
            return 工作区投影工具.投影工作区(工作区)

        return 自身.入队(操作)

    def 删除(自身,请求:dict):
        '去掉一份工作区登记，不删目录和会话。请求含 workspaceId'

        def 操作():
            '登记不存在则 not-found'
            if not 自身.ctx.workspaceRegistry.删除(请求['workspaceId']):#没有这份登记
                raise 工作区失败工具.工作区未找到(请求['workspaceId'])
            return None

        return 自身.入队(操作)

    def 插入到前面(自身,请求:dict)->tuple:
        '在耐久顺序里移动一份工作区。请求含 workspaceId，锚 beforeWorkspaceId 可省略'
        #非法顺序折成 not-found
        try:
            标识列=自身.ctx.workspaceRegistry.插入到前面(
                请求['workspaceId'],
                请求.get('beforeWorkspaceId'),
            )
            return tuple(标识列)
        except 工作区顺序无效错误 as 错误:#点名了未登记的工作区
            raise 工作区失败工具.工作区未找到(错误.工作区号)

    def 按锚重排会话(自身,请求:dict)->工作区视图:
        '在一份工作区的手工顺序里移动会话。请求含 workspaceId、sessionId，锚可省略'
        工作区=自身.要求工作区(请求['workspaceId'])
        锚=请求.get('beforeSessionId')
        #账本里没有会话或锚
        try:
            工作区.按锚重排会话(请求['sessionId'],锚)
        except 工作区移动无效错误 as 错误:
            详情={'workspaceId':请求['workspaceId'],'sessionId':请求['sessionId']}
            if 锚 is not None:
                详情['beforeSessionId']=锚
            raise 远程错误('workspace/move-invalid',str(错误),详情,原因=错误)
        return 工作区投影工具.投影工作区(工作区)

    def 归档会话(自身,请求:dict)->tuple:
        '把已知会话放进全局归档集。stopActivity 为真时先让提供方停掉运行中的工作'
        选项={'stopActivity':True} if 请求.get('stopActivity') is True else {}
        #未知会话或仍在运行
        try:
            自身.ctx.workspaceRegistry.归档会话(请求['sessionId'],选项)
        except 工作区未知会话错误 as 错误:
            raise 远程错误('session/not-found',str(错误),{'sessionId':请求['sessionId']},原因=错误)
        except 工作区活动会话错误 as 错误:
            raise 远程错误(
                'workspace/session-active',
                str(错误),
                {'sessionId':请求['sessionId'],'activity':错误.活动},
                原因=错误,
            )
        return tuple(自身.ctx.workspaceRegistry.归档会话标识列)

    def 取消归档会话(自身,请求:dict)->tuple:
        '从全局归档集去掉会话。本来就没归档也不是错误'
        自身.ctx.workspaceRegistry.取消归档会话(请求['sessionId'])
        return tuple(自身.ctx.workspaceRegistry.归档会话标识列)

    def 钉住会话(自身,请求:dict)->tuple:
        '把已知且未归档的会话放进全局钉住集，最近钉的在前'
        #未知会话或已归档
        try:
            自身.ctx.workspaceRegistry.钉住会话(请求['sessionId'])
        except 工作区未知会话错误 as 错误:
            raise 远程错误('session/not-found',str(错误),{'sessionId':请求['sessionId']},原因=错误)
        except 工作区已归档会话钉住错误 as 错误:
            raise 远程错误('gateway/bad-request',str(错误),{},原因=错误)
        return tuple(自身.ctx.workspaceRegistry.钉住会话标识列)

    def 取消钉住会话(自身,请求:dict)->tuple:
        '从全局钉住集去掉会话。本来就没钉也不是错误'
        自身.ctx.workspaceRegistry.取消钉住会话(请求['sessionId'])
        return tuple(自身.ctx.workspaceRegistry.钉住会话标识列)

    def 要求工作区(自身,标识:object)->object:
        '按 id 获取工作区。没有则抛 not-found'
        工作区=自身.ctx.workspaceRegistry[标识]
        if 工作区 is None:
            raise 工作区失败工具.工作区未找到(标识)
        return 工作区

    def 入队(自身,操作:可调用)->object:
        '等前一次创建或重命名结束后再跑。操作是无参函数'
        with 自身.操作锁:
            return 操作()
