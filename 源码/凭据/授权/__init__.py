'授权能力缝（`ctx.authorization`）服务定义'
from dataclasses import dataclass as 数据类
from ...依赖.cordis import 服务
from ...依赖.工具 import 获取内部数据
from ...模型后端.llm import 不变量错误
from .异常 import 授权错误

@数据类(frozen=True)
class 提交观察:
    '这次授权尝试里有没有提交过凭证记录'
    已提交:bool

@数据类(frozen=True)
class 授权条目:
    '一条已登记流程的公开条目。交给调用方时再组回原键'
    流程键:object
    标签:object
    方法:object
    进行中:bool

    def 成字典(自身):
        '调用方按 key、label、methods、inFlight 读'
        return {
            'key':自身.流程键,
            'label':自身.标签,
            'methods':自身.方法,
            'inFlight':自身.进行中,}

@数据类(frozen=True)
class 授权结果:
    '一次授权尝试的结算。交给调用方时再组回原键'
    状态:str

    def 成字典(自身):
        '调用方按 status 读'
        return {'status':自身.状态}

__all__=[#仅中文公开名
    '授权错误','授权服务','默认',
]

class 授权服务(服务):
    '每个凭证键同时只允许一次授权尝试'
    依赖=['credentials']

    def __init__(自身,上下文):
        '登记为 ctx.authorization'
        super().__init__(上下文,'authorization')
        自身.流程表={}
        自身.运行表={}

    def 注册流程(自身,流程):
        """同一键只能有一个流程；返回拆除器。
        流程为 dict"""
        def 装寿命():
            '登记流程，离开时卸下'
            键=流程['key']
            if 键 in 自身.流程表:
                raise 授权错误(f'授权流程 "{键}" 已经登记')
            自身.流程表[键]=流程
            def 拆():
                '卸下这个流程'
                自身.流程表.pop(键,None)
            return 拆
        return 自身.ctx.副作用(装寿命,'authorization.registerFlow()')

    def 列举(自身):
        '按注册顺序返回公开条目'
        return [自身.条目(流程) for 流程 in 自身.流程表.values()]

    def 描述(自身,键):
        '未知键返回 None'
        流程=自身.流程表[键] if 键 in 自身.流程表 else None
        if 流程 is None:
            return None
        return 自身.条目(流程)

    def 条目(自身,流程):
        """附带 inFlight 标记。
        流程为 dict"""
        键=流程['key']
        return 授权条目(键,流程['label'],流程['methods'],键 in 自身.运行表).成字典()

    def 开始(自身,请求):
        """成功返回 authorized。
        请求为 dict"""
        #查出流程并选定方法；没有流程、方法不对或已经在飞就拒绝
        键=请求['key']
        流程=自身.流程表[键] if 键 in 自身.流程表 else None
        if 流程 is None:
            raise 授权错误(f'没有为 "{键}" 登记授权流程')
        方法=请求['method'] if 'method' in 请求 else None
        if 方法 is None:
            方法=流程['methods'][0]['id']
        有方法=False
        for 候选 in 流程['methods']:
            if 候选['id']==方法:
                有方法=True
                break
        if not 有方法:
            raise 授权错误(f'授权流程 "{键}" 没有方法 "{方法}"')
        if 键 in 自身.运行表:
            raise 授权错误(f'授权尝试 "{键}" 已经在进行')
        #占槽跑尝试。无论成败都释放槽并按结果结算
        自身.运行表[键]=True
        结算='failed'
        try:
            交互=请求['interaction'] if 'interaction' in 请求 else None
            结果=自身.尝试(流程,方法,交互)
            结算=结果.状态
            return 结果.成字典()
        finally:
            自身.运行表.pop(键,None)
            自身.结算(键,结算)

    def 结算(自身,键,结算):
        '监听器失败记日志；INVARIANT 失败重抛'
        不变量失败=None
        事件总线=获取内部数据(自身.ctx,'属性链')['事件']
        监听器列表=获取内部数据(事件总线,'解析监听器')(事件总线,'emit',['authorization/settled',键,结算])
        for 监听器 in 监听器列表:
            try:
                监听器(键,结算)
            except Exception as 错误:#监听器可抛任意类型，扇出契约未钉死
                if isinstance(错误,不变量错误):
                    if 不变量失败 is None:
                        不变量失败=错误
                    continue
                自身.ctx.日志.警告(f'授权：authorization/settled 的监听器失败，键为 {键}')
                自身.ctx.日志.警告(错误)
        if 不变量失败 is not None:
            raise 不变量失败

    def 尝试(自身,流程,方法,交互):
        """流程必须在本尝试内提交凭证记录。
        流程为 dict"""
        #先听本键有没有提交，再把提交、提示和通知交给流程
        观察=提交观察(False)
        def 记录更新(键,*其余):
            '记下本键是否在本尝试内提交'
            nonlocal 观察
            if 键==流程['key']:
                观察=提交观察(True)
        取消监听=自身.ctx.监听('credentials/record-updated',记录更新)
        try:
            def 提示包装(提示):
                '把提示交给交互面'
                return 交互.prompt(提示)
            def 通知包装(通知):
                '通知失败只记日志'
                try:
                    交互.notify(通知)
                except Exception as 错误:
                    自身.ctx.日志.警告('授权：交互面没能显示通知')
                    自身.ctx.日志.警告(错误)
            def 提交记录(记录):
                '本尝试内提交凭证记录'
                def 给出记录(当前):
                    '忽略当前，写入本尝试记录'
                    return 记录
                自身.ctx.credentials.修改记录(流程['key'],给出记录)
            流程['run']({
                'method':方法,
                'commit':提交记录,
                'notify':通知包装,
                'prompt':提示包装,
            })
        finally:
            取消监听()
        #结束时没提交，或提交后又删掉，就拒绝
        if not 观察.已提交:
            raise 授权错误(f'授权流程 "{流程["key"]}" 结束时没有提交凭证记录')
        键=流程['key']
        if hasattr(自身.ctx.credentials,'描述记录') and isinstance(键,str) and '/' in 键:
            描述=自身.ctx.credentials.描述记录(键)
        else:
            描述=自身.ctx.credentials.描述(键)
        if not 描述['configured']:
            raise 授权错误(f'授权流程 "{流程["key"]}" 删掉了凭证记录，而不是提交')
        return 授权结果('authorized')

default=授权服务
