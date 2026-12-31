'会话和宿主目录共用的权威查询与删除。读取走服务字段，变化走广播'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类,replace as 替换
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ....工具.线程调度 import 线程调度器
if 仅类型检查:
    from ....依赖.cordis import 上下文
    from ..日程.日程格式 import 日程记录

__all__=['创建目录源','目录源','目录快照','目录变了']

目录变了='schedule/catalog-changed'#目录源换快照后广播


@数据类(frozen=True)
class 目录快照:
    '''宿主任务目录在界面这一侧的只读形状。
    状态取 loading、ready、error；已落定表示至少成功读过一次；
    读取请求号与读取落定号用来让调用方判断自己见过的那一次是否已经答完。'''
    记录表:tuple=()
    状态:str='loading'
    删除中:tuple=()
    已落定:bool=False
    读取请求号:int=0
    读取落定号:int=0

    def 查记录(自身,标识:str|None)->日程记录|None:
        '按任务标识找目录项。没有这一条时返回 None'
        if 标识 is None:
            return None
        for 记录 in 自身.记录表:
            if 记录.标识==标识:
                return 记录
        return None

    def 换状态(自身,状态:str)->目录快照:
        '只换状态，其余字段沿用'
        return 替换(自身,状态=状态)

    def 换记录(自身,记录表:tuple,请求号:int)->目录快照:
        '换上这一轮读到的记录并标记落定'
        return 替换(
            自身,记录表=记录表,状态='ready',已落定=True,读取落定号=请求号,
        )


class 目录源:
    '目录的唯一所有者。删除返回 deleted、failed 或 pending'

    def __init__(自身,上下文:上下文,依赖:dict):
        '播种空快照，并把远端变更与重连接到自己身上'
        自身.上下文=上下文
        自身.依赖=依赖
        自身.快照=目录快照()
        自身.拆除列=[
            依赖['变更时'](自身.作废),
            依赖['重置时'](自身.作废),
        ]
        自身.生命周期=0
        自身.批处理中=False
        自身.飞行中=None
        自身.飞行请求号=0
        自身.作废()

    def 读快照(自身)->目录快照:
        '当前目录快照。两次变化之间是同一个对象'
        return 自身.快照

    def 发布(自身,下一份:目录快照):
        '换上快照并广播'
        自身.快照=下一份
        自身.上下文.广播(目录变了)

    def 拆除(自身):
        '卸掉远端订阅'
        for 拆除 in 自身.拆除列:
            拆除()
        自身.拆除列=[]

    def 读取(自身,请求号:int,当前代:int):
        '拉一次列表。传输失败和远端失败都变成可重试的 error'
        try:
            结果=自身.依赖['列出']()
        except Exception:
            if 当前代==自身.生命周期:
                自身.发布(自身.快照.换状态('error'))
            return
        if 当前代!=自身.生命周期:
            return
        if 结果.get('ok'):
            自身.发布(自身.快照.换记录(tuple(结果['value']),请求号))
        else:
            自身.发布(自身.快照.换状态('error'))

    def 刷新(自身,取代:bool=False,起始:int=0):
        '同一轮里后到的请求共享这一次读取。取代则另开一次'
        请求号=自身.快照.读取请求号+1
        自身.发布(替换(自身.快照,状态='loading',读取请求号=请求号))
        if (not 取代) and 自身.批处理中 and 自身.飞行中 is not None and 自身.飞行请求号>起始:
            return
        if not 自身.批处理中:
            自身.批处理中=True
            def 清批():
                '这一轮提交结束'
                自身.批处理中=False
            线程调度器.排微任务(清批)
        当前代=自身.生命周期+1
        自身.生命周期=当前代
        待定=object()
        自身.飞行请求号=请求号
        自身.飞行中=待定
        def 收尾():
            '这次读取不再可加入'
            if 自身.飞行中 is 待定:
                自身.飞行中=None
        线程调度器.排微任务(收尾)
        自身.读取(请求号,当前代)

    def 作废(自身):
        '变更或断线重连要盖过正在进行的读取'
        自身.刷新(True)

    def 删除(自身,标识:str)->str:
        '同一条正在删则 pending。确认后强制再读一次'
        if 标识 in 自身.快照.删除中:
            return 'pending'
        开始代=自身.生命周期
        自身.发布(替换(自身.快照,删除中=(*自身.快照.删除中,标识)))
        try:
            结果=自身.依赖['删除'](标识)
        except Exception:
            if 开始代==自身.生命周期:
                留下=tuple(值 for 值 in 自身.快照.删除中 if 值!=标识)
                自身.发布(替换(自身.快照,删除中=留下))
            return 'failed'
        if 开始代!=自身.生命周期:
            return 'deleted' if 结果.get('ok') else 'failed'
        留下=tuple(值 for 值 in 自身.快照.删除中 if 值!=标识)
        自身.发布(替换(自身.快照,删除中=留下))
        if 结果.get('ok'):
            自身.刷新(True)
        return 'deleted' if 结果.get('ok') else 'failed'

    def 重试(自身,起始:int=0):
        '失败或写回之后再读。起始是调用方见过的请求序号'
        自身.刷新(False,起始)


def 创建目录源(上下文:上下文,依赖:dict)->目录源:
    '建一个目录源。寿命由调用方的副作用管'
    return 目录源(上下文,依赖)
