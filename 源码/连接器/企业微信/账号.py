'检查与扫码绑定企业微信 CLI 机器人'
import re

__all__=['绑定执行']

授权链接=re.compile(r'^\s*(https://\S+)\s*$')
状态行=re.compile(r'^Status:[ \t]*(authorized|unauthorized)[ \t]*$',re.M)
机器人行=re.compile(r'^Bot ID:[ \t]*(\S+)[ \t]*$',re.M)

def 取状态(指南):
    return 指南['state']() if callable(指南.get('state')) else 指南['state']

def 检查(指南,控制):
    指南['retry']()
    结果=控制['run']('auth-status',['auth','show'])
    状态=(状态行.search(结果['stdout']) or [None,None])[1]
    if 结果['exitCode']!=0 or 状态 not in ('authorized','unauthorized'):
        raise RuntimeError('wecom：auth show 失败，或打印了无法识别的状态')
    机器人=None
    if 状态=='authorized':
        匹配=机器人行.search(结果['stdout'])
        if 匹配 is not None:
            机器人=匹配.group(1)
    账号={'state':状态,'skills':取状态(指南)}
    if 机器人 is not None:
        账号['botId']=机器人
    控制['publish'](账号)
    return 账号

def 连接(指南,控制):
    控制['stage']('authorizing')
    def 行(流,文本):
        if 流=='stdout':
            匹配=授权链接.match(文本)
            if 匹配 is not None:
                控制['offer'](匹配.group(1))
    初始化=控制['run']('auth-init',['auth','init','--noninteractive','--no-browser'],{'awaitsUser':True,'onLine':行})
    if 初始化['exitCode']!=0:
        raise RuntimeError('wecom：auth init 退出码为 '+str(初始化['exitCode']))
    控制['stage']('checking')
    if 检查(指南,控制)['state']!='authorized':
        raise RuntimeError('wecom：auth init 之后没有授权')

def 绑定执行(指南):
    '返回按指南状态执行账号操作的函数'
    def 执行(种类,控制):
        if 种类=='check':
            检查(指南,控制)
            return
        if 种类=='connect':
            连接(指南,控制)
            return
        raise ValueError('wecom: unknown operation '+str(种类))
    return 执行
