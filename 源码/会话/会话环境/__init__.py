'''记录并应用会话跟随的已存环境。

会话日志用 environment/change 写明它跟随哪个环境；环境的目录存放在工作区注册表里。
每轮开始时，本插件为日志里没有记环境的会话记下环境，并列出环境的目录；
每次模型请求之前，它让 workspace-write 可以在其中可用的目录下修改文件，
并在模型上下文中列出同样的目录。授权与上下文都不存储。'''
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import os
lazy from ...依赖.cordis import 服务
lazy from ...会话.会话投影 import 投影定义
lazy from .目录筛选 import 可用目录, 物理目录
lazy from .跟随 import 其余目录
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...内核.会话 import 会话

__all__=['会话环境插件','其余目录','可用目录','物理目录','环境变更事件名']

环境变更事件名='environment/change'#会话跟随哪个已存环境的耐久记录


def _初态(会话头:object,继承事件数:object)->dict|None:
    '还没有记录时跟随不了任何环境'
    return None


def _应用(状态:dict|None,事件:object)->dict|None:
    '只由 environment/change 推进。最后一条事件决定跟随哪个环境'
    if 事件.类型!=环境变更事件名:
        return 状态
    数据=事件.数据
    return {'id':数据['id']}


def _视图(状态:dict|None)->dict|None:
    '客户端看见的记录。没有时是 None'
    return None if 状态 is None else {'id':状态['id']}


环境投影定义=投影定义(
    'environment',1,None,_初态,_应用,_视图,None,
)


class 已登记:
    '一个活会话已登记的东西。授权归本插件的上下文所有'
    def __init__(自身,智能体:object):
        '初始没有列表、没有授权'
        自身.智能体=智能体
        自身.已列目录=None#最近一次从注册表列出的其余目录
        自身.目录=()#已授权并在上下文里列出的目录
        自身.拆除=()

    def 释放(自身):
        '归还全部授权'
        for 拆 in 自身.拆除:
            拆()
        自身.拆除=()
        自身.目录=()


class 会话环境插件(服务):
    '''记录会话跟随哪个已存环境，并让每个活会话的其余目录跟着它。

    登记归本插件的上下文所有，卸载即全部移除。'''
    依赖=['agents','sandboxPolicy','sessionProjections','systemPrompt']
    可选依赖=['fs']#没有文件系统服务时，目录按原始拼写授权与列出

    def __init__(自身,上下文:上下文):
        '登记服务并接线'
        super().__init__(上下文,'sessionEnvironment')
        自身._登记={}#会话号到已登记
        自身._已处置=set()#已拆除的智能体
        自身._排队={}#会话号到在跑的读取
        自身._不可读={}#会话号到已警告过的目录

    def 初始化(自身)->object:
        '登记投影，挂监听与上下文贡献'
        上下文=自身.ctx
        上下文.sessionProjections.登记(环境投影定义)

        def 挂上下文(提示上下文:上下文,*位置参数:object):
            def 文本(组装上下文:dict)->str:
                '按已登记的目录渲染一句。没有目录就不贡献'
                智能体=组装上下文['agent'] if 'agent' in 组装上下文 else None
                if 智能体 is None:
                    return ''
                登记=自身._登记.get(智能体.session.id)
                if 登记 is None or len(登记.目录)==0:
                    return ''
                return '本会话的其余目录：'+紧凑目录列表(登记.目录)+'。'
            提示上下文.systemPrompt.上下文(
                'session-environment:other-directories',
                提示上下文.systemPrompt.获取上下文顺序('OTHER_DIRECTORIES'),
                文本,
                None,
                True,
            )
        上下文.依赖启动(['systemPrompt'],挂上下文)

        def 创建(派发对象:object,载荷:dict,*其余:object):
            '智能体创建时先读一次'
            自身._刷新(载荷['agent'],False)
        上下文.监听('agent/created',创建)

        def 步进前(派发对象:object,载荷:dict,下一步:可调用)->object:
            '每轮第一步记环境并列目录，每步再检查一次列出的目录'
            自身._刷新(载荷['agent'],载荷['step']==1)
            return 下一步()
        上下文.监听('agent/pre-step',步进前)

        def 处置(派发对象:object,载荷:dict,*其余:object):
            '拆除时归还授权'
            智能体=载荷['agent']
            自身._已处置.add(id(智能体))
            登记=自身._登记.pop(智能体.session.id,None)
            if 登记 is not None and 登记.智能体 is 智能体:
                登记.释放()
        上下文.监听('agent/disposed',处置)

        def 拆除全部():
            '卸载时归还全部授权'
            for 登记 in list(自身._登记.values()):
                登记.释放()
            自身._登记.clear()
        上下文.副作用(拆除全部,'session-environment: 归还全部目录授权')

    def _状态(自身,智能体:object)->已登记|None:
        '取这个智能体的登记。换了智能体就先归还旧的'
        if id(智能体) in 自身._已处置:
            return None
        会话号=智能体.session.id
        已知=自身._登记.get(会话号)
        if 已知 is not None and 已知.智能体 is 智能体:
            return 已知
        if 已知 is not None:
            已知.释放()
        登记=已登记(智能体)
        自身._登记[会话号]=登记
        return 登记

    def _记录跟随环境(自身,会话:会话)->str|None:
        '轮次开始时确定跟随哪个环境。没有记录就写下一条'
        已记=自身.ctx.sessionProjections.状态(会话,'environment')
        if 已记 is not None:
            return 已记['id']
        注册表=自身.ctx.获取服务('workspaceRegistry',False)
        跟随=None
        if 注册表 is not None:
            工作区=注册表.按会话解析(会话.id)
            if 工作区 is not None:
                跟随=工作区.默认环境标识
        if 跟随 is None:
            会话头=会话.header
            来源=会话头['origin'] if 'origin' in 会话头 else None
            父会话=会话头['parentSession'] if 'parentSession' in 会话头 else None
            if 来源=='subagent' and 父会话 is not None:
                父=自身.ctx.agents.获取(父会话)
                if 父 is not None:
                    父记=自身.ctx.sessionProjections.状态(父.session,'environment')
                    if 父记 is not None:
                        跟随=父记['id']
        if 跟随 is not None:
            会话.追加(环境变更事件名,{'id':跟随})
        return 跟随

    def _刷新(自身,智能体:object,轮次开始:bool):
        '把一次读取排在该会话先前的读取之后。失败保留原登记'
        会话号=智能体.session.id
        先前=自身._排队.get(会话号)
        自身._排队[会话号]=会话号
        try:
            自身._读取(智能体,轮次开始)
        except Exception as 错误:
            自身.ctx.日志.警告(
                'session-environment: 无法应用会话环境，登记保持原样：'+str(错误),
            )
        finally:
            自身._排队.pop(会话号,None)

    def _读取(自身,智能体:object,轮次开始:bool):
        '列出环境的其余目录，挑出可用目录并登记授权'
        会话=智能体.session
        登记=自身._状态(智能体)
        if 登记 is None:
            return
        if 轮次开始 or 登记.已列目录 is None:
            跟随=自身._记录跟随环境(会话) if 轮次开始 else _已记环境(自身.ctx,会话)
            注册表=自身.ctx.获取服务('workspaceRegistry',False)
            会话头=会话.header
            主目录=会话头['cwd'] if 'cwd' in 会话头 else None
            登记.已列目录=() if 跟随 is None else 其余目录(注册表,跟随,主目录)
        列出的=登记.已列目录
        目录=()
        if len(列出的)>0:
            主=自身._主目录(会话)
            目录=可用目录(lambda 路径: 自身._检查(会话,路径),主,列出的)
        if 自身._登记.get(会话.id) is not 登记:
            return
        if tuple(登记.目录)==tuple(目录):
            return
        自身._登记授权(登记,目录)

    def _主目录(自身,会话:会话)->str|None:
        '会话起始目录的物理路径。目录不见了就退回原始拼写'
        会话头=会话.header
        工作目录=会话头['cwd'] if 'cwd' in 会话头 else None
        if 工作目录 is None:
            return None
        实际=自身._检查(会话,工作目录)
        return 工作目录 if 实际 is None else 实际

    def _检查(自身,会话:会话,路径:str)->str|None:
        '解析成现存目录的物理路径。查不了就当成不存在，并每会话每目录只警告一次'
        文件系统=自身.ctx.获取服务('fs',False)
        if 文件系统 is None:
            return 路径 if os.path.isdir(路径) else None
        try:
            目标=文件系统.解析(路径)
            元数据=文件系统.状态(目标)
            if 元数据 is None or 元数据.类型!='directory':
                return None
            return 文件系统.进程路径(目标)
        except Exception as 错误:
            已报=自身._不可读.setdefault(会话.id,set())
            if 路径 not in 已报:
                已报.add(路径)
                自身.ctx.日志.警告(
                    'session-environment: 无法检查目录，按不存在处理：'+str(错误),
                )
            return None

    def _登记授权(自身,登记:已登记,目录:tuple):
        '替换已登记的授权与目录列表'
        登记.释放()
        拆列表=[]
        try:
            for 目录项 in 目录:
                拆列表.append(自身.ctx.sandboxPolicy.登记可写根(登记.智能体.session,目录项))
        except Exception as 错误:
            登记.拆除=拆列表
            登记.释放()
            自身.ctx.日志.警告(
                'session-environment: 无法登记目录授权：'+str(错误),
            )
            return
        登记.拆除=拆列表
        登记.目录=目录


def _已记环境(上下文:上下文,会话:会话)->str|None:
    '读已记录的跟随环境'
    已记=上下文.sessionProjections.状态(会话,'environment')
    return None if 已记 is None else 已记['id']


def 紧凑目录列表(目录:tuple)->str:
    '把目录列表写成一句紧凑 JSON'
    from ...基础设施.通用工具 import 紧凑json编码
    return 紧凑json编码(list(目录))


default=会话环境插件
