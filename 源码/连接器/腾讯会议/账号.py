'检查、登录与退出腾讯会议 CLI 默认账号'
import re

__all__=['绑定执行']

登录链接=re.compile(r'^authorize url: (https://\S+)[ \t]*$')
未登录=re.compile(r'^[ \t]*(?:Not logged in|Session has expired)\.',re.M)
已登录=re.compile(r'^Logged in$',re.M)
刷新过期=re.compile(r'^[ \t]*RefreshToken:[ \t]+expired\b',re.M)
用户名行=re.compile(r'^[ \t]*UserName:[ \t]+(\S.*?)[ \t]*$',re.M)

def 取状态(指南):
    return 指南['state']() if callable(指南.get('state')) else 指南['state']

def 读状态(输出):
    if 未登录.search(输出):
        return {'state':'signed-out'}
    if not 已登录.search(输出):
        return None
    if 刷新过期.search(输出):
        return {'state':'signed-out'}
    匹配=用户名行.search(输出)
    if 匹配 is None:
        return {'state':'unverified'}
    return {'state':'connected','userName':匹配.group(1)}

def 检查(指南,控制):
    指南['retry']()
    结果=控制['run']('auth-status',['auth','status'])
    登录=读状态(结果['stdout']) if 结果['exitCode']==0 else None
    if 登录 is None:
        raise RuntimeError('tencent-meeting：auth status 失败，或打印了无法识别的状态')
    账号={**登录,'skills':取状态(指南)}
    控制['publish'](账号)
    return 账号

def 登录(指南,控制):
    控制['stage']('authorizing')
    def 行(流,文本):
        if 流=='stdout':
            匹配=登录链接.match(文本)
            if 匹配 is not None:
                控制['offer'](匹配.group(1))
    结果=控制['run']('auth-login',['auth','login','--no-browser'],{'awaitsUser':True,'onLine':行})
    if 结果['exitCode']!=0:
        raise RuntimeError('tencent-meeting：auth login 退出码为 '+str(结果['exitCode']))
    控制['stage']('checking')
    if 检查(指南,控制)['state']!='connected':
        raise RuntimeError('tencent-meeting：auth login 之后没有通过核验的登录')

def 退出(指南,控制):
    控制['stage']('signing-out')
    结果=控制['run']('auth-logout',['auth','logout'])
    if 结果['exitCode']!=0:
        raise RuntimeError('tencent-meeting：auth logout 退出码为 '+str(结果['exitCode']))
    检查(指南,控制)

def 绑定执行(指南):
    '返回按指南状态执行账号操作的函数'
    def 执行(种类,控制):
        if 种类=='check':
            检查(指南,控制)
            return
        if 种类=='sign-in':
            登录(指南,控制)
            return
        if 种类=='sign-out':
            退出(指南,控制)
            return
        raise ValueError('tencent-meeting: unknown operation '+str(种类))
    return 执行
