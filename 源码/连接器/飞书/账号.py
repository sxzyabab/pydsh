'检查、连接与退出飞书 CLI 默认账号'
import json,re

__all__=['执行操作']

配置链接=re.compile(r'^\s*(https://\S+)\s*$')
已退出={'missing','not_configured','needs_refresh'}

def 解析json(参数,输出):
    try:
        return json.loads(输出)
    except (TypeError,ValueError,json.JSONDecodeError) as 错误:
        raise RuntimeError('lark-cli '+' '.join(参数)+' returned invalid JSON') from 错误

def 记录(控制,账号,openId=None):
    控制['publish'](账号)
    return {'account':账号,'openId':openId}

def 检查(控制):
    参数=['auth','status','--verify','--json']
    结果=控制['run']('auth-status',参数)
    if 结果['exitCode']!=0:
        体=解析json(参数,结果['stderr'])
        if not (isinstance(体,dict) and 体.get('ok') is False and isinstance(体.get('error'),dict) and 体['error'].get('subtype')=='not_configured'):
            raise RuntimeError('feishu: auth status failed')
        return 记录(控制,{'state':'unconfigured'})
    状态=解析json(参数,结果['stdout'])
    if not isinstance(状态,dict) or not isinstance(状态.get('appId'),str) or not 状态['appId']:
        raise RuntimeError('feishu: auth status failed')
    用户=((状态.get('identities') or {}).get('user')) or {}
    应用=状态['appId']
    if 用户.get('available') and 用户.get('verified') is True:
        账号={'state':'connected','appId':应用}
        if 用户.get('userName'):
            账号['userName']=用户['userName']
    else:
        账号={'state':'signed-out' if 用户.get('status') in 已退出 else 'unverified','appId':应用}
    return 记录(控制,账号,用户.get('openId'))

def 链接应用(控制):
    控制['stage']('configuring')
    已提供=False
    def 行(流,文本):
        nonlocal 已提供
        if 流=='stderr' and not 已提供:
            匹配=配置链接.match(文本)
            if 匹配 is not None:
                已提供=控制['offer'](匹配.group(1))
    设置=控制['run']('config-init',['config','init','--new'],{'awaitsUser':True,'onLine':行})
    if 设置['exitCode']!=0:
        raise RuntimeError('feishu: config init failed')
    控制['stage']('checking')
    if 检查(控制)['account']['state']=='unconfigured':
        raise RuntimeError('feishu：config init 之后没有应用')

def 登录(控制):
    控制['stage']('authorizing')
    完成事件=None
    def 行(流,文本):
        nonlocal 完成事件
        if 流!='stdout' or not 文本.startswith('{'):
            return
        try:
            事件=json.loads(文本)
        except (TypeError,ValueError,json.JSONDecodeError):
            return
        if isinstance(事件,dict) and 事件.get('event')=='device_authorization' and isinstance(事件.get('verification_uri_complete'),str):
            控制['offer'](事件['verification_uri_complete'])
        if isinstance(事件,dict) and 事件.get('event')=='authorization_complete' and isinstance(事件.get('user_open_id'),str):
            完成事件=事件
    登录结果=控制['run']('auth-login',['auth','login','--json'],{'awaitsUser':True,'onLine':行})
    if 完成事件 is None or (登录结果['exitCode']!=0 and not (登录结果['exitCode']==3 and 完成事件.get('missing'))):
        raise RuntimeError('feishu：auth login 没有完成')
    控制['stage']('verifying')
    找到=检查(控制)
    if 找到['account']['state']!='connected' or 找到.get('openId')!=完成事件['user_open_id']:
        raise RuntimeError('feishu：登录未能通过核验')

def 执行操作(种类,控制):
    '完成一次账号操作'
    if 种类=='check':
        检查(控制)
        return
    if 种类=='link-app':
        链接应用(控制)
        return
    if 种类=='sign-in':
        登录(控制)
        return
    if 种类=='sign-out':
        控制['stage']('signing-out')
        结果=控制['run']('auth-logout',['auth','logout','--json'])
        if 结果['exitCode']!=0:
            raise RuntimeError('feishu: auth logout failed')
        检查(控制)
        return
    raise ValueError('feishu: unknown operation '+str(种类))
