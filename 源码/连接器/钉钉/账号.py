'检查、登录与退出钉钉 dws 账号'
import json,re

__all__=['绑定执行']

授权链接=re.compile(r'^\s*(https://\S+)\s*$')
不确定=frozenset(['local_state_requires_repair','local_state_unreadable','ciphertext_key_mismatch','dek_missing','keychain_unavailable'])

def 解析状态(输出):
    try:
        值=json.loads(输出)
    except (TypeError,ValueError,json.JSONDecodeError):
        return None
    if not isinstance(值,dict) or not isinstance(值.get('authenticated'),bool):
        return None
    return 值

def 读账号(状态):
    if not 状态['authenticated']:
        原因=状态.get('reason')
        return {'state':'unverified' if 原因 in 不确定 else 'signed-out'}
    账号={'state':'connected'}
    if 状态.get('user_name'):
        账号['userName']=状态['user_name']
    if 状态.get('corp_name'):
        账号['corpName']=状态['corp_name']
    return 账号

def 读配置档(状态):
    if not 状态['authenticated']:
        return None
    组织=状态.get('corp_id')
    用户=状态.get('user_id')
    if not 组织 or not 用户:
        return None
    return 组织+':'+用户

def 绑定执行(发行):
    '返回绑定到 dws 安装的账号操作函数'
    当前配置档=None
    def 检查(控制):
        '还没安装时先下载，再按 auth status 发布账号'
        nonlocal 当前配置档
        if not 发行.installed():
            控制['stage']('downloading')
            try:
                发行.install()
            except Exception:
                控制['publish']({'state':'not-installed'})
                raise
            控制['stage']('checking')
        结果=控制['run']('auth-status',['auth','status','--format','json'])
        状态=解析状态(结果['stdout']) if 结果['exitCode']==0 else None
        if 状态 is None:
            raise RuntimeError('dingtalk：auth status 失败，或打印了无法识别的状态')
        账号=读账号(状态)
        当前配置档=读配置档(状态)
        控制['publish'](账号)
        return 账号
    def 登录(控制):
        控制['stage']('authorizing')
        def 行(流,文本):
            if 流=='stderr':
                匹配=授权链接.match(文本)
                if 匹配 is not None:
                    控制['offer'](匹配.group(1))
        结果=控制['run']('auth-login',['auth','login','--no-browser','--format','json'],{'awaitsUser':True,'onLine':行})
        if 结果['exitCode']!=0:
            raise RuntimeError('dingtalk：auth login 退出码为 '+str(结果['exitCode']))
        控制['stage']('checking')
        if 检查(控制)['state']!='connected':
            raise RuntimeError('dingtalk：auth login 之后没有已登录账号')
    def 退出(控制):
        if 当前配置档 is None:
            raise RuntimeError('dingtalk：没有可登出的已登录账号')
        控制['stage']('signing-out')
        结果=控制['run']('auth-logout',['auth','logout','--profile',当前配置档])
        if 结果['exitCode']!=0:
            raise RuntimeError('dingtalk：auth logout 退出码为 '+str(结果['exitCode']))
        检查(控制)
    def 执行(种类,控制):
        if 种类=='check':
            检查(控制)
            return
        if 种类=='sign-in':
            登录(控制)
            return
        if 种类=='sign-out':
            退出(控制)
            return
        raise ValueError('dingtalk: unknown operation '+str(种类))
    return 执行
