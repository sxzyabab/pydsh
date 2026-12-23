'飞书应用对它那个连接器机器人的就绪检查：以应用自己的身份读版本与订阅，报出还缺什么'
from __future__ import annotations
from .异常 import 即时通讯连接器飞书错误,即时通讯连接器飞书协议错误
from .清单 import 必需项,启动页地址,控制台地址,权限页地址,平台主机表

__all__=['检查应用','就绪请求']

已发布状态=1
待审核状态=3
缺权限码=99991672


class 就绪请求:
    '一次就绪检查要看的东西'

    def __init__(自身,应用标识:str,密钥:str,选项:dict,传输:object,超时毫秒:int|float):
        '应用自己的凭据，加传输与时限'
        自身.appId=应用标识
        自身.secret=密钥
        自身.options=选项
        自身.transport=传输
        自身.timeoutMs=超时毫秒


class 凭据被拒错误(即时通讯连接器飞书错误):
    '平台不认这个应用 id 或密钥'


class 缺权限错误(即时通讯连接器飞书错误):
    '应用缺少读自己配置所需的权限'
    def __init__(自身,地址:str,码:int,消息:object):
        '平台给出的数字码写进消息，调用方靠类型分流'
        super().__init__(f'{地址} 回答了 {码}：{消息 if 消息 is not None else "没有消息"}')


def 检查应用(请求:就绪请求)->dict:
    '交回 ready、incomplete（带问题清单）或 unknown'
    #先换租户令牌，凭据被拒直接报 incomplete
    基础=平台主机表[请求.options['platform']]['open']+'/'
    try:
        令牌=取租户令牌(请求,基础)
    except 凭据被拒错误 as 错误:
        return {'kind':'incomplete','issues':[{'code':'credentials','message':'应用 id 或密钥被拒绝：'+str(错误)}]}
    #读版本和应用；读不了自己的配置报 unreadable
    根=基础+'open-apis/application/v6/applications/'+请求.appId
    try:
        版本=读取(请求,根+'/app_versions?lang=zh_cn&page_size=2',令牌)
        条目=版本['data'].get('items') if isinstance(版本.get('data'),dict) else None
        条目=[] if 条目 is None else 条目
        已发布=None
        for 项 in 条目:
            if 项.get('status')==已发布状态 and 项.get('publish_time') not in (None,''):
                已发布=项
                break
        if 已发布 is None:
            return {'kind':'incomplete','issues':[未发布问题(请求,条目)]}
        应用=读取(请求,根+'?lang=zh_cn',令牌)
    except 缺权限错误 as 错误:
        return {'kind':'incomplete','issues':[{
            'code':'unreadable',
            'message':'应用读不了自己的配置；它申请的权限可能还在等审批。'+str(错误),
            'url':权限页地址(请求.options['platform'],请求.appId),
        }]}
    except 即时通讯连接器飞书错误 as 错误:
        return {'kind':'unknown','error':str(错误)}
    #对照必需的权限、事件和回调，缺的每类一条问题
    必需=必需项(请求.options)
    缺={
        'scopes':缺项(必需['scopes'],已授权限(已发布)),
        'events':缺项(必需['events'],已订阅事件(已发布)),
        'callbacks':缺项(必需['callbacks'],已订阅回调(应用)),
    }
    地址=启动页地址(请求.options['platform'],请求.appId,缺)
    问题列表=[]
    if len(缺['scopes'])>0:
        问题列表.append({'code':'scopes','message':'必需权限还没有授予。','items':缺['scopes'],'url':地址})
    if len(缺['events'])>0:
        问题列表.append({'code':'events','message':'必需事件还没有订阅。','items':缺['events'],'url':地址})
    if len(缺['callbacks'])>0:
        问题列表.append({'code':'callbacks','message':'必需回调还没有订阅。','items':缺['callbacks'],'url':地址})
    if len(问题列表)==0:
        return {'kind':'ready'}
    return {'kind':'incomplete','issues':问题列表}


def 未发布问题(请求:就绪请求,条目:list)->dict:
    '没有已发布版本时的那个问题：最新一版是否在等审核'
    地址=控制台地址(请求.options['platform'],请求.appId)
    if len(条目)>0 and 条目[0].get('status')==待审核状态:
        return {'code':'review','message':'最新应用版本在等管理员审核。','url':地址}
    return {'code':'unpublished','message':'应用还没有发布任何版本。','url':地址}


def 取租户令牌(请求:就绪请求,基础:str)->str:
    '用应用自己的凭据换一个租户访问令牌'
    载荷=请求.transport.提交(基础+'open-apis/auth/v3/tenant_access_token/internal',
        {'app_id':请求.appId,'app_secret':请求.secret},请求.timeoutMs)
    if not isinstance(载荷,dict):
        raise 即时通讯连接器飞书协议错误('飞书令牌端点返回的不是对象')
    令牌=载荷.get('tenant_access_token')
    if isinstance(令牌,str) and len(令牌)>0:
        return 令牌
    raise 凭据被拒错误('code '+str(载荷.get('code'))+'：'+str(载荷.get('msg')))


def 读取(请求:就绪请求,地址:str,令牌:str)->dict:
    '一次带令牌的读；平台用错误码回答时按缺权限或协议错误分流'
    载荷=请求.transport.读取(地址,令牌,请求.timeoutMs)
    if not isinstance(载荷,dict):
        raise 即时通讯连接器飞书协议错误(f'{地址} 的响应不是对象')
    错误=载荷.get('code')
    if isinstance(错误,int) and 错误!=0:
        if 错误==缺权限码:
            raise 缺权限错误(地址,错误,载荷.get('msg'))
        raise 即时通讯连接器飞书协议错误(f'{地址} 回答了错误码 {错误}：{载荷.get("msg")}')
    return 载荷


def 已授权限(已发布:dict)->list:
    '一个已发布版本里带租户身份的权限项'
    结果=[]
    作用域=已发布.get('scopes')
    if 作用域 is None:
        return 结果
    for 项 in 作用域:
        类型=项.get('token_types')
        if 类型 is not None and 'tenant' not in 类型:
            continue
        名字=项.get('scope')
        if isinstance(名字,str):
            结果.append(名字)
    return 结果


def 已订阅事件(已发布:dict)->list:
    '一个已发布版本订阅的事件'
    结果=[]
    事件表=已发布.get('event_infos')
    if 事件表 is None:
        return 结果
    for 项 in 事件表:
        名字=项.get('event_type')
        if isinstance(名字,str):
            结果.append(名字)
    return 结果


def 已订阅回调(应用:object)->list:
    '应用订阅的回调'
    if not isinstance(应用,dict):
        return []
    数据=应用.get('data')
    if not isinstance(数据,dict):
        return []
    记录=数据.get('app')
    if not isinstance(记录,dict):
        return []
    回调=记录.get('callback_info')
    if not isinstance(回调,dict):
        return []
    列表=回调.get('subscribed_callbacks')
    if not isinstance(列表,list):
        return []
    return [项 for 项 in 列表 if isinstance(项,str)]


def 缺项(必需:list,已有:list)->list:
    '必需项里还没有的那些'
    已有集=set(已有)
    return [项 for 项 in 必需 if 项 not in 已有集]
