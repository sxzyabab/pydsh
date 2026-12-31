'飞书平台插件的入口：把 lark 登记进连接器，直到插件被拆掉'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from urllib.parse import quote,urlencode,urlsplit
if 仅类型检查:
    from ...依赖.cordis import 上下文
lazy from .异常 import (
    即时通讯连接器飞书错误,
    即时通讯连接器飞书协议错误,
    即时通讯连接器飞书过期,
    即时通讯连接器飞书被拒,
)
lazy from .传输 import http传输
lazy from .平台 import 选项模式,适配器服务名,默认请求超时毫秒,平台标识
lazy from .登记 import (
    系统等待,
    登记来源,
    默认间隔秒,
    默认过期秒,
    最长间隔毫秒,
    登记协议工具,
)
lazy from .就绪 import (
    就绪请求,
    已发布状态,
    待审核状态,
    凭据被拒错误,
    缺权限错误,
    就绪读取工具,
    缺项工具,
)
lazy from .清单 import (
    权限项工具,
    附加项工具,
    平台主机表,
    可选权限,
    可选事件,
)

__all__=['即时通讯连接器飞书插件']


class 即时通讯连接器飞书插件:
    '把 lark 平台登记进连接器，取不到适配器就拒绝'
    依赖=['imConnector','http']

    def __init__(自身,上下文:上下文):
        '记下上下文'
        自身.上下文=上下文

    def 初始化(自身):
        上下文=自身.上下文
        适配器=上下文.获取服务(适配器服务名,False)
        if 适配器 is None:
            raise 即时通讯连接器飞书协议错误(
                '飞书平台需要一个已挂载的平台适配器（'+适配器服务名+'）；请加载飞书适配器包')
        传输=http传输(默认请求超时毫秒)
        时钟=系统等待()
        超时毫秒=默认请求超时毫秒

        def 撒托里标识(应用标识:str)->str:
            '一个飞书应用在 satori 里的机器人标识'
            return 'lark:'+应用标识

        def 适配器配置(机器人:dict,选项:dict,密钥:str)->dict:
            '一个机器人对应的适配器配置；其余项保留适配器默认值'
            配置={
                'platform':选项['platform'],
                'appId':机器人['appId'],
                'appSecret':密钥,
                'cardStreaming':选项['cardStreaming'],
                'callbacks':选项['callbacks'],
            }
            if 选项.get('allowAtAll') is not None:
                配置['allowAtAll']=选项['allowAtAll']
            return 配置

        def 开通(会话:dict)->dict:
            '让人类扫一次码创建一个应用，再把它的凭据交回'

            def 通告页(页:dict):
                '开通页的提示：页面地址与用户码'
                会话['notify']({
                    'message':'用飞书或 Lark 应用扫这个二维码，或者打开链接，创建机器人应用。',
                    'url':页['url'],
                    'code':页['userCode'],
                })

            必需=权限项工具.必需项(会话['options'])
            选项={
                'platform':会话['options']['platform'],
                'name':会话['label'],
                'items':{
                    'scopes':必需['scopes']+list(可选权限),
                    'events':必需['events']+list(可选事件),
                    'callbacks':必需['callbacks'],
                },
                'post':传输,
                'clock':时钟,
                'timeoutMs':超时毫秒,
                'onPage':通告页,
            }
            平台=选项['platform']
            提交=选项['post']
            开始=提交.提交(登记协议工具.端点('feishu'),{
                'action':'begin',
                'archetype':'PersonalAgent',
                'auth_method':'client_secret',
                'request_user_info':'open_id tenant_brand',
            },选项.get('timeoutMs',30000))
            if not isinstance(开始,dict) or 开始.get('error') is not None:
                if not isinstance(开始,dict):
                    开始原因='响应不符合预期'
                else:
                    开始原因=开始.get('error_description')
                    if 开始原因 is None:
                        开始原因=开始.get('error')
                    if 开始原因 is None:
                        开始原因='响应不符合预期'
                    else:
                        开始原因=str(开始原因)
                raise 即时通讯连接器飞书协议错误('飞书应用登记无法开始：'+开始原因)
            if not 开始.get('device_code') or not 开始.get('user_code'):
                raise 即时通讯连接器飞书协议错误('飞书应用登记无法开始：响应没有带上设备码或用户码')
            设备码=开始['device_code']
            用户码=开始['user_code']
            过期秒=开始.get('expire_in')
            if 过期秒 is None:
                过期秒=开始.get('expires_in')
            过期秒=登记协议工具.正数之(过期秒,默认过期秒)
            过期时刻=时钟.现在()+过期秒*1000
            完整=开始.get('verification_uri_complete')
            路径='/page/launcher'
            查询=''
            if 完整 is not None:
                拆开=urlsplit(完整)
                路径=拆开.path
                查询='?'+拆开.query if len(拆开.query)>0 else ''
            参数=[
                ('user_code',用户码),
                ('from','sdk'),
                ('tp','sdk'),
                ('source',登记来源),
                ('name',选项['name']),
                ('createOnly','true'),
                ('addons',附加项工具.编码附加项(选项['items'])),
            ]
            页面=平台主机表[平台]['open']+路径+(查询+'&' if len(查询)>0 else '?')+urlencode(参数)
            选项['onPage']({'url':页面,'userCode':用户码,'expiresAt':过期时刻})
            间隔毫秒=登记协议工具.正数之(开始.get('interval'),默认间隔秒)*1000
            轮询平台='feishu'
            已切换=False
            首轮=True
            while True:
                if not 首轮:
                    时钟.等待(间隔毫秒)
                首轮=False
                if 时钟.现在()>=过期时刻:
                    raise 即时通讯连接器飞书过期('飞书应用登记在确认之前就过期了')
                try:
                    回答=提交.提交(登记协议工具.端点(轮询平台),{'action':'poll','device_code':设备码},选项.get('timeoutMs',30000))
                except 即时通讯连接器飞书错误:
                    回答=None
                if not isinstance(回答,dict):
                    间隔毫秒=min(间隔毫秒+1000,最长间隔毫秒)
                    continue
                用户=回答.get('user_info') or {}
                品牌=登记协议工具.品牌之(用户.get('tenant_brand'))
                if not 已切换 and 品牌 is not None and 品牌!=轮询平台:
                    轮询平台=品牌
                    已切换=True
                    首轮=True
                    continue
                错误=回答.get('error')
                if 错误 is None:
                    if not 回答.get('client_id') or not 回答.get('client_secret'):
                        continue
                    if 品牌 is not None and 品牌!=轮询平台:
                        raise 即时通讯连接器飞书协议错误(
                            f'飞书应用登记在 {轮询平台} 上签发了凭据，而租户属于 {品牌}')
                    应用={'appId':回答['client_id'],'secret':回答['client_secret'],
                        'openId':用户.get('open_id'),'platform':轮询平台}
                    return {
                        'appId':应用['appId'],
                        'secret':应用['secret'],
                        'owner':应用.get('openId'),
                        'options':{'platform':应用['platform']},
                    }
                if 错误=='authorization_pending':
                    continue
                if 错误=='slow_down':
                    间隔毫秒=min(间隔毫秒+5000,最长间隔毫秒)
                    continue
                if 错误=='access_denied':
                    raise 即时通讯连接器飞书被拒('飞书应用登记被拒绝')
                if 错误 in ('expired_token','invalid_grant'):
                    raise 即时通讯连接器飞书过期('飞书应用登记在确认之前就过期了')
                原因=回答.get('error_description') or 错误
                raise 即时通讯连接器飞书协议错误(f'飞书应用登记失败：{原因}')

        def 检查(机器人:dict,选项:dict,密钥:str)->dict:
            '查看应用是否已经配好'
            请求=就绪请求(机器人['appId'],密钥,选项,传输,超时毫秒)
            基础=平台主机表[请求.options['platform']]['open']+'/'
            try:
                载荷=请求.transport.提交(基础+'open-apis/auth/v3/tenant_access_token/internal',
                    {'app_id':请求.appId,'app_secret':请求.secret},请求.timeoutMs)
                if not isinstance(载荷,dict):
                    raise 即时通讯连接器飞书协议错误('飞书令牌端点返回的不是对象')
                令牌=载荷.get('tenant_access_token')
                if not (isinstance(令牌,str) and len(令牌)>0):
                    raise 凭据被拒错误('code '+str(载荷.get('code'))+'：'+str(载荷.get('msg')))
            except 凭据被拒错误 as 错误:
                return {'kind':'incomplete','issues':[{'code':'credentials','message':'应用 id 或密钥被拒绝：'+str(错误)}]}
            根=基础+'open-apis/application/v6/applications/'+请求.appId
            try:
                版本=就绪读取工具.读取(请求,根+'/app_versions?lang=zh_cn&page_size=2',令牌)
                条目=版本['data'].get('items') if isinstance(版本.get('data'),dict) else None
                条目=[] if 条目 is None else 条目
                已发布=None
                for 项 in 条目:
                    if 项.get('status')==已发布状态 and 项.get('publish_time') not in (None,''):
                        已发布=项
                        break
                if 已发布 is None:
                    地址=平台主机表[请求.options['platform']]['open']+'/app/'+quote(请求.appId,safe='')
                    if len(条目)>0 and 条目[0].get('status')==待审核状态:
                        未发布={'code':'review','message':'最新应用版本在等管理员审核。','url':地址}
                    else:
                        未发布={'code':'unpublished','message':'应用还没有发布任何版本。','url':地址}
                    return {'kind':'incomplete','issues':[未发布]}
                应用=就绪读取工具.读取(请求,根+'?lang=zh_cn',令牌)
            except 缺权限错误 as 错误:
                return {'kind':'incomplete','issues':[{
                    'code':'unreadable',
                    'message':'应用读不了自己的配置；它申请的权限可能还在等审批。'+str(错误),
                    'url':平台主机表[请求.options['platform']]['open']+'/app/'+quote(请求.appId,safe='')+'/auth',
                }]}
            except 即时通讯连接器飞书错误 as 错误:
                return {'kind':'unknown','error':str(错误)}
            必需=权限项工具.必需项(请求.options)
            已授权限=[]
            作用域=已发布.get('scopes')
            if 作用域 is not None:
                for 项 in 作用域:
                    类型=项.get('token_types')
                    if 类型 is not None and 'tenant' not in 类型:
                        continue
                    名字=项.get('scope')
                    if isinstance(名字,str):
                        已授权限.append(名字)
            已订阅事件=[]
            事件表=已发布.get('event_infos')
            if 事件表 is not None:
                for 项 in 事件表:
                    名字=项.get('event_type')
                    if isinstance(名字,str):
                        已订阅事件.append(名字)
            if not isinstance(应用,dict):
                已订阅回调=[]
            else:
                数据=应用.get('data')
                if not isinstance(数据,dict):
                    已订阅回调=[]
                else:
                    记录=数据.get('app')
                    if not isinstance(记录,dict):
                        已订阅回调=[]
                    else:
                        回调=记录.get('callback_info')
                        if not isinstance(回调,dict):
                            已订阅回调=[]
                        else:
                            列表=回调.get('subscribed_callbacks')
                            if not isinstance(列表,list):
                                已订阅回调=[]
                            else:
                                已订阅回调=[项 for 项 in 列表 if isinstance(项,str)]
            缺={
                'scopes':缺项工具.缺项(必需['scopes'],已授权限),
                'events':缺项工具.缺项(必需['events'],已订阅事件),
                'callbacks':缺项工具.缺项(必需['callbacks'],已订阅回调),
            }
            地址=平台主机表[请求.options['platform']]['open']+'/page/launcher?'+urlencode({
                'clientID':请求.appId,
                'addons':附加项工具.编码附加项(缺),
            })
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

        登记体={
            'id':平台标识,
            'options':选项模式(),
            'adapter':适配器,
            'satoriId':撒托里标识,
            'adapterConfig':适配器配置,
            'provision':开通,
            'check':检查,
        }
        撤销=上下文.imConnector.登记平台(登记体)

        def 寿命():
            '拆插件时撤掉平台登记，该平台的机器人一起停'
            def 拆除():
                撤销()
            return 拆除
        上下文.副作用(寿命,'imConnector.registerPlatform(lark)')
