'QQ 平台插件的入口：把 qq 登记进连接器，直到插件被拆掉'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
if 仅类型检查:
    from ...依赖.cordis import 上下文
lazy from .异常 import 即时通讯连接器qq错误
lazy import base64,secrets
lazy from urllib.parse import quote,urlencode
lazy from cryptography.hazmat.primitives.ciphers.aead import AESGCM as 认证加密
lazy from .平台 import http提交者,等待者,选项模式,适配器服务名,默认请求超时毫秒,平台标识
lazy from .绑定 import 绑定主机,绑定来源,轮询间隔毫秒,已绑定,已过期
lazy from .就绪 import 就绪请求,令牌地址

__all__=['即时通讯连接器qq插件']


class 即时通讯连接器qq插件:
    '把 qq 登记进连接器。没有适配器就报这个平台，不拖垮连接器'
    依赖=['imConnector','http']

    def __init__(自身,上下文:上下文):
        '记下上下文'
        自身.上下文=上下文

    def 初始化(自身):
        上下文=自身.上下文
        适配器=上下文.获取服务(适配器服务名,False)
        if 适配器 is None:
            raise 即时通讯连接器qq错误(
                'QQ 平台需要一个已挂载的平台适配器（'+适配器服务名+'）；请加载 QQ 适配器包')
        提交=http提交者(默认请求超时毫秒)
        时钟=等待者()
        超时毫秒=默认请求超时毫秒

        def 撒托里标识(应用标识:str)->str:
            '一个 QQ 应用在 satori 里的机器人标识'
            return 'qq:'+应用标识

        def 适配器配置(机器人:dict,选项:dict,密钥:str)->dict:
            '一个机器人对应的适配器配置；其余项保留适配器默认值'
            return {
                'appId':机器人['appId'],
                'secret':密钥,
                'sandbox':选项['sandbox'],
                'markdown':选项['markdown'],
                'keyboard':选项['keyboard'],
                'stream':选项['stream'],
            }

        def 开通(会话:dict)->dict:
            '让人类扫码绑定一个机器人，再把凭据交回'

            def 通告页(地址:str):
                '绑定页的提示：地址就是页面本身'
                会话['notify']({'message':'用手机 QQ 扫这个二维码，或者在手机上打开链接，绑定机器人。','url':地址})

            while True:
                密钥=secrets.token_bytes(32)
                创建=提交.提交(绑定主机+'/lite/create_bind_task',
                    {'key':base64.b64encode(密钥).decode('ascii')},超时毫秒)
                if not isinstance(创建,dict) or 创建.get('retcode')!=0:
                    任务标识=None
                else:
                    数据=创建.get('data')
                    if not isinstance(数据,dict):
                        任务标识=None
                    else:
                        任务标识=数据.get('task_id')
                if 任务标识 is None:
                    if not isinstance(创建,dict):
                        原因='响应不符合预期'
                    elif 创建.get('msg') is not None:
                        原因=创建['msg']
                    else:
                        原因='retcode '+str(创建.get('retcode'))
                    raise 即时通讯连接器qq错误(f'QQ 绑定任务无法创建：{原因}')
                通告页(绑定主机+'/qqbot/openclaw/connect.html?'+urlencode({
                    'task_id':任务标识,
                    'source':绑定来源,
                    '_wv':'2',
                }))
                已绑=None
                while True:
                    try:
                        回答=提交.提交(绑定主机+'/lite/poll_bind_result',{'task_id':任务标识},超时毫秒)
                    except 即时通讯连接器qq错误:
                        回答=None
                    if not isinstance(回答,dict) or 回答.get('retcode')!=0:
                        #失败、被拒或读不懂的轮询按平台自己的客户端那样同间隔重试
                        时钟.等待(轮询间隔毫秒)
                        continue
                    数据=回答.get('data') or {}
                    状态=数据.get('status')
                    if 状态==已过期:
                        已绑=None
                        break
                    if 状态==已绑定:
                        应用标识=数据.get('bot_appid')
                        密文=数据.get('bot_encrypt_secret')
                        if 应用标识 is None or len(str(应用标识))==0 or not 密文:
                            raise 即时通讯连接器qq错误('QQ 绑定回答没有带上机器人凭据')
                        try:
                            字节=base64.b64decode(密文,validate=True)
                        except ValueError as 错误:
                            raise 即时通讯连接器qq错误(f'绑定的 QQ 机器人密钥不是合法 base64：{错误}') from None
                        if len(字节)<28:
                            raise 即时通讯连接器qq错误('绑定的 QQ 机器人密钥被截断')
                        try:
                            明文=认证加密(密钥).decrypt(字节[:12],字节[12:],None)
                        except Exception as 错误:
                            #标签对不上就是密文坏了，或者密钥不是这一条任务的；两种都是这份密钥不可用
                            raise 即时通讯连接器qq错误(f'绑定的 QQ 机器人密钥无法解密：{错误}') from None
                        结果={'appId':str(应用标识),'secret':明文.decode('utf-8')}
                        if 数据.get('user_openid'):
                            结果['openId']=数据['user_openid']
                        已绑=结果
                        break
                    时钟.等待(轮询间隔毫秒)
                if 已绑 is not None:
                    return {'appId':已绑['appId'],'secret':已绑['secret'],'owner':已绑.get('openId')}

        def 检查(机器人:dict,选项:dict,密钥:str)->dict:
            '查看平台是否认这份凭据'
            请求=就绪请求(机器人['appId'],密钥,提交,超时毫秒)
            try:
                载荷=请求.submit.提交(令牌地址,{'appId':请求.appId,'clientSecret':请求.secret},请求.timeoutMs)
            except 即时通讯连接器qq错误 as 错误:
                return {'kind':'unknown','error':str(错误)}
            if not isinstance(载荷,dict):
                return {'kind':'unknown','error':f'{令牌地址} 的响应不是对象'}
            if 载荷.get('access_token'):
                return {'kind':'ready'}
            if 载荷.get('code') is None:
                return {'kind':'unknown','error':f'{令牌地址} 没有签发访问令牌'}
            原因=载荷.get('message')
            if 原因 is None:
                原因='code '+str(载荷['code'])
            return {'kind':'incomplete','issues':[{'code':'credentials','message':'应用 id 或密钥被拒绝：'+原因}]}

        def 头像(机器人:dict,用户标识:str)->str:
            '机器人的应用看这个用户时的头像'
            return ('https://thirdqq.qlogo.cn/qqapp/'+quote(机器人['appId'],safe='')+'/'
                +quote(用户标识,safe='')+'/100')

        登记体={
            'id':平台标识,
            'options':选项模式(),
            'adapter':适配器,
            'satoriId':撒托里标识,
            'adapterConfig':适配器配置,
            'provision':开通,
            'check':检查,
            'userAvatar':头像,
        }
        撤销=上下文.imConnector.登记平台(登记体)

        def 寿命():
            '拆插件时撤掉平台登记，该平台的机器人一起停'
            def 拆除():
                撤销()
            return 拆除
        上下文.副作用(寿命,'imConnector.registerPlatform(qq)')
