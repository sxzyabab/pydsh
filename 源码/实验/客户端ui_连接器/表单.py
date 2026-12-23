'''服务器表单的草稿，以及它在服务器条目之间的转换。

服务器条目就是 mcp 管理器配置里 `servers` 下的一条。草稿里的请求头、环境变量与参数按文本存，
一行一项：键值行写作 `名称=值`，参数一行一个。这样输入框里正在敲的半行不会被提前拆散。'''
from __future__ import annotations
import re
from dataclasses import dataclass as 数据类
from urllib.parse import urlsplit

__all__=[
    '服务器名模式','授权名模式','服务器草稿','问题表',
    '空草稿','读草稿','校验草稿','写出条目','含表达式','读键值文本',
]

服务器名模式=re.compile(r'[A-Za-z0-9_-]{1,32}')
#授权的凭据键 mcp-client/<名称> 只接受这种键段
授权名模式=re.compile(r'[a-z][a-z0-9-]*')
#加载器把带这个键的映射当 !!js 表达式求值，表单改不了这种行
表达式键='__jsExpr'
#保存会把这几项重新写一遍。其余已存字段（例如 enabled 与各项超时）原样保留
表单字段=('transport','url','headers','command','args','env','cwd','oauth')
#保存只重写 oauth 的这两项，其余（授权的凭据键等）原样保留
授权表单字段=('clientId','scope')

问题表={
    'name-invalid':'名称只能包含字母、数字、- 和 _，最多 32 个字符。',
    'name-taken':'已有同名的服务器。',
    'url-invalid':'请填写 http 或 https 地址。',
    'command-missing':'请填写命令。',
    'token-missing':'请填写令牌。',
    'row-key-missing':'每一行都要写成 名称=值。',
    'row-key-reserved':'名称不能是 __jsExpr。',
    'row-key-duplicate':'同名行只能有一行。',
    'authorization-header':'使用 Bearer 令牌时，不能再单独写 Authorization 请求头。',
    'name-oauth':'使用 OAuth 时，名称只能包含小写字母、数字和 -，并以字母开头。',
}


@数据类(frozen=True)
class 服务器草稿:
    '表单编辑的全部字段。请求头、环境变量与参数都是多行文本'
    名称:str=''
    传输:str='streamable-http'
    网址:str=''
    请求头:str=''
    命令:str=''
    参数:str=''
    环境:str=''
    工作目录:str=''
    认证:str='none'
    令牌:str=''
    客户端标识:str=''
    范围:str=''


def 空草稿()->服务器草稿:
    '新服务器的草稿。一台不带认证的远程服务器'
    return 服务器草稿()


def _文本(值:object)->str:
    '配置里的字符串；其余类型一律当空串'
    return 值 if isinstance(值,str) else ''


def _映射(值:object)->dict:
    '配置里的映射；数组与标量一律当空表'
    return 值 if isinstance(值,dict) else {}


def 含表达式(值:object)->bool:
    '值里有没有 !!js 表达式。加载器会在服务器启动时求值，表单改不了这种行'
    if isinstance(值,list):
        for 项 in 值:
            if 含表达式(项):
                return True
        return False
    字段=_映射(值)
    if isinstance(字段.get(表达式键),str):
        return True
    for 项 in 字段.values():
        if 含表达式(项):
            return True
    return False


def _键值文本(值表:dict)->str:
    '配置里的键值表摊成多行文本'
    行=[]
    for 键,值 in 值表.items():
        行.append(键+'='+_文本(值))
    return '\n'.join(行)


def 读键值文本(文本:str)->list:
    '多行文本读回键值对。没有等号的行按整行当键，值留空；空行跳过'
    对=[]
    for 行 in 文本.split('\n'):
        if 行.strip()=='':
            continue
        if '=' in 行:
            键,值=行.split('=',1)
        else:
            键,值=行,''
        对.append((键.strip(),值.strip()))
    return 对


def 读草稿(名称:str,配置:dict)->服务器草稿:
    '把一条配置读成草稿。Authorization 里带 Bearer 令牌的读成令牌认证'
    请求头=_映射(配置.get('headers'))
    令牌=''
    其余={}
    for 键,值 in 请求头.items():
        if 键.lower()=='authorization' and _文本(值).startswith('Bearer '):
            令牌=_文本(值)[len('Bearer '):]
            continue
        其余[键]=值
    参数=[]
    if isinstance(配置.get('args'),list):
        参数=[_文本(项) for 项 in 配置['args']]
    授权=_映射(配置.get('oauth'))
    if 令牌!='':
        认证='token'
    elif 'oauth' in 配置:
        认证='oauth'
    else:
        认证='none'
    return 服务器草稿(
        名称=名称,
        传输='stdio' if 配置.get('transport')=='stdio' else 'streamable-http',
        网址=_文本(配置.get('url')),
        请求头=_键值文本(其余),
        命令=_文本(配置.get('command')),
        参数='\n'.join(参数),
        环境=_键值文本(_映射(配置.get('env'))),
        工作目录=_文本(配置.get('cwd')),
        认证=认证,
        令牌=令牌,
        客户端标识=_文本(授权.get('clientId')),
        范围=_文本(授权.get('scope')),
    )


def 校验草稿(草稿:服务器草稿,他人名称:list,原配置:dict|None=None)->list:
    '列出这份草稿为什么不能保存。空表就是能保存'
    if 原配置 is None:
        原配置={}
    问题=[]
    if 服务器名模式.fullmatch(草稿.名称) is None:
        问题.append('name-invalid')
    elif 草稿.名称 in 他人名称:
        问题.append('name-taken')
    键值=读键值文本(草稿.环境 if 草稿.传输=='stdio' else 草稿.请求头)
    已见=set()
    for 键,值 in 键值:
        if 键=='':
            问题.append('row-key-missing')
            break
    for 键,值 in 键值:
        if 键==表达式键:
            问题.append('row-key-reserved')
            break
    for 键,值 in 键值:
        if 键 in 已见:
            问题.append('row-key-duplicate')
            break
        已见.add(键)
    if 草稿.传输=='stdio':
        if 草稿.命令.strip()=='':
            问题.append('command-missing')
        return 问题
    if urlsplit(草稿.网址.strip()).scheme not in ('http','https'):
        问题.append('url-invalid')
    if 草稿.认证=='token' and 草稿.令牌.strip()=='':
        问题.append('token-missing')
    if 草稿.认证=='token':
        for 键,值 in 读键值文本(草稿.请求头):
            if 键.lower()=='authorization':
                问题.append('authorization-header')
                break
    #原配置没有授权的凭据键时，授权键由名称决定，名称得符合键段格式
    授权=_映射(原配置.get('oauth'))
    要名称=草稿.认证=='oauth' and 'credentialKey' not in 授权
    if 要名称 and 服务器名模式.fullmatch(草稿.名称) is not None and 授权名模式.fullmatch(草稿.名称) is None:
        问题.append('name-oauth')
    return 问题


def 写出条目(草稿:服务器草稿,原配置:dict|None=None)->dict:
    '''草稿写成一条服务器配置，原配置里表单不编辑的字段原样保留。

    令牌写成 Authorization 请求头。本仓库的 mcp 客户端不展开凭据模板，所以这里存字面值。'''
    if 原配置 is None:
        原配置={}
    条目={}
    for 键,值 in 原配置.items():
        if 键 not in 表单字段:
            条目[键]=值
    if 草稿.传输=='stdio':
        条目['transport']='stdio'
        条目['command']=草稿.命令.strip()
        条目['args']=[行.strip() for 行 in 草稿.参数.split('\n') if 行.strip()!='']
        条目['env']={键:值 for 键,值 in 读键值文本(草稿.环境)}
        if 草稿.工作目录.strip()!='':
            条目['cwd']=草稿.工作目录.strip()
        return 条目
    请求头={键:值 for 键,值 in 读键值文本(草稿.请求头)}
    if 草稿.认证=='token':
        请求头['Authorization']='Bearer '+草稿.令牌.strip()
    条目['transport']='streamable-http'
    条目['url']=草稿.网址.strip()
    条目['headers']=请求头
    if 草稿.认证!='oauth':
        return 条目
    授权={'credentialKey':'mcp-client/'+草稿.名称}
    for 键,值 in _映射(原配置.get('oauth')).items():
        if 键 not in 授权表单字段:
            授权[键]=值
    if 草稿.客户端标识.strip()!='':
        授权['clientId']=草稿.客户端标识.strip()
    if 草稿.范围.strip()!='':
        授权['scope']=草稿.范围.strip()
    条目['oauth']=授权
    return 条目
