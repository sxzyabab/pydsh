'对话框呈现的所有者身份。读不懂就是 unknown，不靠显示名猜'
from __future__ import annotations
lazy import re
lazy from urllib.parse import parse_qsl,quote,urlencode,urlsplit,urlunsplit
__all__=['未知所有者身份','读所有者身份','可以创建分享','登录返回地址','所有者登录链接']

未知所有者身份={'state':'unknown','relay':''}
已知状态={'verified','expired','unverified','relay-unsupported'}
图片地址=re.compile(r'^https?://',re.IGNORECASE)
秘密参数=re.compile(r'token|secret|credential|ticket|signature|passcode',re.IGNORECASE)
秘密参数整词={'code','key','sig','apikey'}


def 读文本(来源:object,字段名:str)->str|None:
    '非空字符串才算数'
    if not isinstance(来源,dict):
        return None
    文本=来源.get(字段名)
    if isinstance(文本,str) and 文本!='':
        return 文本
    return None


def 读所有者身份(原文:object,中继:str)->dict:
    '宿主直接给状态。不认识的状态，或另一台中继的回答，都不当成已登录'
    #不是对象就 unknown
    if not isinstance(原文,dict):
        if 中继=='':
            return dict(未知所有者身份)
        return {'state':'unknown','relay':中继}

    #不认识的状态也不当成已登录
    状态=读文本(原文,'state')
    if 状态 is None or 状态 not in 已知状态:
        return {'state':'unknown','relay':中继}

    #另一台中继的回答标成地址换了
    报出=读文本(原文,'relay')
    显示名=读文本(原文,'displayName')
    if 报出 is not None and 中继!='' and 报出!=中继:
        换了={'state':'relay-changed','relay':中继}
        if 显示名 is not None:
            换了['displayName']=显示名
        return 换了

    #认得的字段照抄
    结果={'state':状态,'relay':中继}
    if 显示名 is not None:
        结果['displayName']=显示名
    头像=读文本(原文,'avatarUrl')
    if 头像 is not None and 图片地址.match(头像) is not None:
        结果['avatarUrl']=头像
    主体=读文本(原文,'subjectId')
    if 主体 is not None:
        结果['subjectId']=主体
    到期=读文本(原文,'expiresAt')
    if 到期 is not None:
        结果['expiresAt']=到期
    if 原文.get('renewed') is True:
        结果['renewed']=True
    return 结果


def 可以创建分享(状态:object)->bool:
    '只有 verified 才让创建'
    return isinstance(状态,dict) and 状态.get('state')=='verified'


def 是秘密参数(参数名:str)->bool:
    '参数名像凭据就不许跟着回跳'
    小写=参数名.lower()
    if 秘密参数.search(小写) is not None:
        return True
    return 小写 in 秘密参数整词


def 登录返回地址(当前:str)->str:
    '去掉凭据参数和片段。解析不了就原样返回'
    try:
        网址分段=urlsplit(当前)
    except ValueError:
        return 当前
    if 网址分段.scheme not in ('http','https') or 网址分段.netloc=='':
        return 当前
    保留=[]
    for 参数名,参数值 in parse_qsl(网址分段.query,keep_blank_values=True):
        if 是秘密参数(参数名):
            continue
        保留.append((参数名,参数值))
    return urlunsplit((网址分段.scheme,网址分段.netloc,网址分段.path,urlencode(保留),''))


def 所有者登录链接(中继:str,当前:str)->str:
    '中继的验证入口，回跳地址已经去掉凭据'
    基=re.sub(r'/+$','',中继)
    return 基+'/__liveshare/auth/start?returnTo='+quote(登录返回地址(当前),safe='')
