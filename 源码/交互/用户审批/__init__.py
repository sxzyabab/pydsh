'审批插件。先记审计，再按会话策略决定问不问人'
import uuid
from ...依赖.cordis import 服务
from ...依赖.schemastery import 枚举字段
from ...模型后端.llm import 创建用户消息
from ...内核.作用域 import 作用域目标
from .异常 import 用户审批错误

审批策略=('ask','never')
审批结果=('allowed-once','rejected','cancelled','unavailable')
永不句=('本会话已关闭审批提示：需要审批的动作会被自动拒绝'
    '——不要请求沙箱升级（不要设置 `sandbox_permissions`）。')
询问句=('审批策略：询问。需要审批的操作可以通过已配置的应答方询问；'
    '没有可用应答方时，请求按失败关闭。')
配置模式={
    'policy':枚举字段('ask','never',默认值='ask'),
}

def 生效审批策略(事件列表):
    '日志里最后一条 approval/policy。从没切过则是 None，调用方再套配置默认'
    if 事件列表 is None:
        return None
    for 事件 in reversed(事件列表):
        if 事件['type']=='approval/policy':
            return 事件['data']['policy']
    return None

def 有打开回合(事件列表):
    '最近的回合边界是 turn/start 才算打开。审计对必须落在回合里'
    if 事件列表 is None:
        return False
    for 事件 in reversed(事件列表):
        类型=事件['type']
        if 类型=='turn/start':
            return True
        if 类型=='turn/end':
            return False
    return False

def 设审批策略(会话,策略):
    '只追加策略事件。会话初始化用这个，不往模型上下文里插切换句'
    if 策略 not in 审批策略:
        raise TypeError('审批策略只能是 "ask" 或 "never"')
    会话.追加('approval/policy',{'policy':策略})

class 审批插件(服务):
    '问人之前先套会话策略，并把提问和裁决配成审计对'
    Config=配置模式
    def __init__(自身,ctx,配置):
        '以 approval 名安装，系统提示词就绪后再贡献策略句'
        super().__init__(ctx,'approval')
        自身.配置=配置
        def 挂提示(提示上下文,*位置参数):
            def 文本(组装上下文):
                '该智能体当前策略对应的系统提示句'
                智能体=组装上下文['agent'] if 'agent' in 组装上下文 else None
                if 智能体 is None:
                    return ''
                if 自身.生效策略(智能体.session)=='never':
                    return 永不句
                return 询问句
            提示上下文.systemPrompt.上下文({
                'name':'approval:policy',
                'order':115,
                'text':文本,
            })
        自身.ctx.依赖启动(['systemPrompt'],挂提示)

    def 读取配置审批(自身):
        '配置里的策略，没有则是 ask'
        if 'policy' in 自身.配置 and 自身.配置['policy'] is not None:
            return 自身.配置['policy']
        return 'ask'

    def 设策略(自身,智能体,策略):
        '切换存活智能体的策略，并把变化写进下一步模型输入。没变则什么都不写'
        先前=自身.生效策略(智能体.session)
        if 先前==策略:
            return
        设审批策略(智能体.session,策略)
        智能体.注入(创建用户消息({
            'content':[{
                'type':'text',
                'text':f'审批策略已从 "{先前}" 改为 "{策略}"（由用户更改）。',
            }],
            'source':{'kind':'user-approval'},#生产者来源
        }))

    def 请求(自身,请求):
        '请求是 dict，至少要有 agent 和 toolName。callId、reason、signal 可缺'
        智能体=请求['agent']
        会话=智能体.session
        if not 有打开回合(会话.events):
            raise 用户审批错误(
                'approval.request() 出现在未打开的回合之外：approval/asked 与 approval/decided 这一对审计'
                '必须包在回合里（回合之间的裸事件在重新加载时是崩溃尾巴垃圾）。'
                '请在需要该决定的回合内部询问。'
            )
        配对=str(uuid.uuid4())
        提问载荷={'id':配对,'toolName':请求['toolName']}
        调用标识=请求['callId'] if 'callId' in 请求 else None
        if 调用标识 is not None:
            提问载荷['callId']=调用标识
        原因=请求['reason'] if 'reason' in 请求 else None
        if 原因 is not None:
            提问载荷['reason']=原因
        会话.追加('approval/asked',提问载荷)
        结果=自身.决定(请求,会话)
        会话.追加('approval/decided',{'id':配对,'outcome':结果})
        return 结果

    def 生效策略(自身,会话):
        '日志里的策略优先，否则用配置，再没有就是 ask'
        覆盖=生效审批策略(会话.events)
        if 覆盖 is not None:
            return 覆盖
        return 自身.读取配置审批()

    def 决定(自身,请求,会话):
        'never 不问人。回答者抛出或给出词表外的值，都当成 unavailable'
        if 自身.生效策略(会话)=='never':
            return 'rejected'
        def 默认不可用(*_位置参数):
            return 'unavailable'
        try:
            结果=自身.ctx.链式拦截(
                作用域目标(自身,请求['agent']),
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

__all__=[
    '审批策略','审批结果','永不句','询问句','配置模式',
    '生效审批策略','有打开回合','设审批策略',
    '用户审批错误','审批插件',
]
default=审批插件
