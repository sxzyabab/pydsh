'审批插件。先记审计，再按会话策略决定问不问人'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查,Literal
lazy from dataclasses import dataclass as 数据类
lazy import uuid
lazy from pydantic import BaseModel,ConfigDict,Field
lazy from ...依赖.cordis import 服务
lazy from ...模型后端.llm import 消息工具
lazy from ...内核.作用域 import 作用域载体
lazy from . import 异常
lazy from .异常 import 用户审批错误
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...内核.会话 import 会话

__all__=[
    '审批策略','审批结果','永不句','询问句','审批配置',
    '审批日志工具',
    '用户审批错误','审批插件',
]

审批策略=('ask','never')
审批结果=('allowed-once','rejected','cancelled','unavailable')
永不句=('本会话已关闭审批提示：需要审批的动作会被自动拒绝'
    '——不要请求沙箱升级（不要设置 `sandbox_permissions`）。')
询问句=('审批策略：询问。需要审批的操作可以通过已配置的应答方询问；'
    '没有可用应答方时，请求按失败关闭。')


class 审批配置(BaseModel):
    '审批插件的配置。缺席的键取默认值，未知键拒绝'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    策略:Literal['ask','never']=Field('ask',alias='policy',description='没有会话内覆盖时问不问人')

################################ 审计对 ################################

@数据类(frozen=True)
class 待审批项:
    '一次待批的审计对身份。approval/asked 与 approval/decided 共用同一个编号'
    编号:str
    工具名:str
    调用标识:str|None=None
    理由:object=None

    @classmethod
    def 新建(类,请求:dict)->待审批项:
        '插件事件边界的一次请求收成待批项。toolName 必填，callId 与 reason 缺省时不进审计'
        return 类(
            str(uuid.uuid4()),
            请求['toolName'],
            请求['callId'] if 'callId' in 请求 else None,
            请求['reason'] if 'reason' in 请求 else None)

    def 转字典(自身)->dict:
        'approval/asked 的落盘键名。缺席的可选键不补 null'
        载荷={'id':自身.编号,'toolName':自身.工具名}
        if 自身.调用标识 is not None:
            载荷['callId']=自身.调用标识
        if 自身.理由 is not None:
            载荷['reason']=自身.理由
        return 载荷

    def 组裁决载荷(自身,结局:str)->dict:
        'approval/decided 的落盘键名，与询问载荷同一个编号'
        return {'id':自身.编号,'outcome':结局}

################################ 会话日志 ################################

class 审批日志工具:
    '会话日志上的审批事实：策略覆盖、回合边界，以及策略覆盖的唯一写入'
    @staticmethod
    def 生效审批策略(事件列表:object)->str|None:
        '日志里最后一条 approval/policy。从没切过则是 None，调用方再套配置默认'
        if 事件列表 is None:
            return None
        for 事件 in reversed(事件列表):
            if 事件.类型=='approval/policy':
                return 事件.数据['policy']
        return None

    @staticmethod
    def 有打开回合(事件列表:object)->bool:
        '最近的回合边界是 turn/start 才算打开。审计对必须落在回合里'
        if 事件列表 is None:
            return False
        for 事件 in reversed(事件列表):
            类型=事件.类型
            if 类型=='turn/start':
                return True
            if 类型=='turn/end':
                return False
        return False

    @staticmethod
    def 设审批策略(会话:会话,策略:str):
        '只追加策略事件。会话初始化用这个，不往模型上下文里插切换句'
        if 策略 not in 审批策略:
            raise TypeError('审批策略只能是 "ask" 或 "never"')
        会话.追加('approval/policy',{'policy':策略})

################################ 服务 ################################

class 审批插件(服务):
    '问人之前先套会话策略，并把提问和裁决配成审计对'
    Config=审批配置
    def __init__(自身,ctx:上下文,配置:审批配置):
        '以 approval 名安装，系统提示词就绪后再贡献策略句'
        super().__init__(ctx,'approval')
        自身.配置=配置
        def 挂提示(提示上下文:上下文,*位置参数:object):
            '系统提示词服务就绪后，按当前策略贡献这一段'
            def 文本(组装上下文:dict)->str:
                '该智能体当前策略对应的系统提示句'
                智能体=组装上下文['agent'] if 'agent' in 组装上下文 else None
                if 智能体 is None:
                    return ''
                if 自身.生效策略(智能体.session)=='never':
                    return 永不句
                return 询问句
            提示上下文.systemPrompt.上下文(
                'approval:policy',
                提示上下文.systemPrompt.获取上下文顺序('APPROVAL_POLICY'),
                文本,
            )
        自身.ctx.依赖启动(['systemPrompt'],挂提示)

    def 读取配置审批(自身)->str:
        '配置里的策略'
        return 自身.配置.策略

    def 设策略(自身,智能体:object,策略:str):
        '切换存活智能体的策略，并把变化写进下一步模型输入。没变则什么都不写'
        先前=自身.生效策略(智能体.session)
        if 先前==策略:
            return
        审批日志工具.设审批策略(智能体.session,策略)
        智能体.注入(消息工具.创建用户消息({
            'content':[{
                'type':'text',
                'text':f'审批策略已从 "{先前}" 改为 "{策略}"（由用户更改）。',
            }],
            'source':{'kind':'user-approval'},#生产者来源
        }))

    def 请求(自身,请求:dict)->str:
        '''问一次审批，并把提问与裁决记成审计对。

        请求是插件事件边界上的 dict：agent 与 toolName 必填，callId、reason 可缺，
        signal 归应答方解释，这里不读。
        回合没有打开时抛 用户审批错误，且一条事件都不追加；两条审计的追加失败时异常照常上抛。'''
        智能体=请求['agent']
        会话=智能体.session
        if not 审批日志工具.有打开回合(会话.events):
            raise 用户审批错误(
                'approval.request() 出现在未打开的回合之外：approval/asked 与 approval/decided 这一对审计'
                '必须包在回合里（回合之间的裸事件在重新加载时是崩溃尾巴垃圾）。'
                '请在需要该决定的回合内部询问。'
            )
        待批=待审批项.新建(请求)
        会话.追加('approval/asked',待批.转字典())
        结局=自身.决定(请求)
        会话.追加('approval/decided',待批.组裁决载荷(结局))
        return 结局

    def 生效策略(自身,会话:会话)->str:
        '日志里的策略优先，否则用配置，再没有就是 ask'
        覆盖=审批日志工具.生效审批策略(会话.events)
        if 覆盖 is not None:
            return 覆盖
        return 自身.读取配置审批()

    def 覆盖于(自身,会话:会话)->str|None:
        '只读会话日志里的策略覆盖，不套配置默认。从没切过则是 None'
        return 审批日志工具.生效审批策略(会话.events)

    def 决定(自身,请求:dict)->str:
        '''套会话策略，再把这次询问交给应答方链。

        永不策略在这里直接拒绝，不进应答方链。应答方抛出、或交回词表外的值时都收成
        unavailable 返回，不向调用方抛出；两者都是失败关闭，唯一放行是 allowed-once。'''
        会话=请求['agent'].session
        if 自身.生效策略(会话)=='never':
            return 'rejected'
        def 默认不可用(*忽略参数:object)->str:
            '没有应答方认领时的失败关闭结果'
            return 'unavailable'
        try:
            结果=自身.ctx.链式拦截(
                作用域载体.为目标构建(自身,请求['agent']),
                'approval/request',
                请求,
                默认不可用,
            )
        except Exception as 回答者错误:
            自身.ctx.日志.警告(f'审批回答者抛出，按不可用闭合：{回答者错误}')
            return 'unavailable'
        if 结果 in 审批结果:
            return 结果
        return 'unavailable'

default=审批插件
