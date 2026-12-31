'把已安装目录提供方的登录流登记到授权缝'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ...凭据.凭据 import 凭证工具
lazy from ...凭据.授权 import 授权方法,授权流程
lazy from .目录 import 目录工具
lazy from .认证 import 认证工具
lazy from .模型 import 模型工具
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=('登录工具',)#仅中文公开名

class 登录工具:
    '派爱登录事件与提示到服务词表的重述，以及授权流的登记'
    @staticmethod
    def 登录方法(提供方:object)->list:
        '一个目录提供方提供的登录方法；最偏好在前'
        方法列表=[]
        if 提供方 is None:
            return 方法列表
        认证=getattr(提供方,'auth',None)
        if 认证 is None:
            return 方法列表
        oauth=getattr(认证,'oauth',None)
        if oauth is not None:
            标签=getattr(oauth,'loginLabel',None) or getattr(oauth,'name',None) or 'OAuth'
            方法列表.append(授权方法('oauth',标签))
        api键=getattr(认证,'apiKey',None)
        if api键 is not None and getattr(api键,'login',None) is not None:
            方法列表.append(授权方法('api-key',getattr(api键,'name',None) or 'API Key'))
        return 方法列表

    @staticmethod
    def 中继(事件:object,会话:object):
        '用服务词表重述一次 pi-ai 登录事件'
        类型=getattr(事件,'type',None)

        def 读取属性(属性名:str,默认:object=None)->object:
            return getattr(事件,属性名,默认)
        if 类型=='info':
            链接列表=读取属性('links') or []
            首链=链接列表[0] if len(链接列表)>0 else None
            通知={'message':读取属性('message')}
            if 首链 is not None:
                地址=getattr(首链,'url',None)
                if 地址 is not None:
                    通知['url']=地址
            会话.通知(通知)
            return
        if 类型=='auth_url':
            会话.通知({
                'message':读取属性('instructions') or '打开此页面以继续登录。',
                'url':读取属性('url'),
            })
            return
        if 类型=='device_code':
            会话.通知({
                'message':'在验证页输入此代码以完成登录。',
                'url':读取属性('verificationUri'),
                'code':读取属性('userCode'),
            })
            return
        if 类型=='progress':
            会话.通知({'message':读取属性('message')})
            return
        #认不出的事件也要通知，避免登录看起来停住
        会话.通知({'message':'正在登录…'})

    @staticmethod
    def 重述(提示:object)->dict:
        '用服务词表重述一次 pi-ai 提示'
        类型=getattr(提示,'type',None)
        if 类型=='select':
            return {'kind':'select','message':提示.message,'options':提示.options}
        if 类型=='secret':
            结果={'kind':'secret','message':提示.message}
            占位=getattr(提示,'placeholder',None)
            if 占位 is not None:
                结果['placeholder']=占位
            return 结果
        结果={'kind':'text','message':提示.message}
        占位=getattr(提示,'placeholder',None)
        if 占位 is not None:
            结果['placeholder']=占位
        return 结果

    @classmethod
    def 登记派爱登录流(类,上下文:上下文,认证注入:object):
        '为每个自带登录的已安装提供方登记一条授权流'
        for 提供方标识 in 目录工具.标识列表():
            提供方=目录工具.提供方(提供方标识)
            方法列表=类.登录方法(提供方)
            if 提供方 is None or len(方法列表)==0:
                continue
            if not 凭证工具.是否凭证键段(提供方标识):
                上下文.日志.警告(
                    f'llm-pi-ai: 目录提供方 "{提供方标识}" 不能作为凭证记录地址，不提供登录',
                )
                continue

            def 执行登录(会话:object,标识:str=提供方标识,登录提供方:object=提供方):
                '一次登录尝试。会话是授权会话对象'
                模型集合=模型工具.创建模型集(认证注入)
                模型集合.setProvider(登录提供方)
                类型='oauth' if 会话.方法=='oauth' else 'api_key'

                def 通知(事件:object):
                    类.中继(事件,会话)

                def 提问(提示:object)->object:
                    return 会话.提示(类.重述(提示))
                模型集合.login(标识,类型,{
                    'notify':通知,
                    'prompt':提问,
                })
            上下文.authorization.注册流程(授权流程(
                流程键=认证工具.记录键于(提供方标识),
                标签=getattr(提供方,'name',提供方标识),
                方法=tuple(方法列表),
                执行=执行登录,
            ))
