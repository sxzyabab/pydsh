'DeepSeek Messages 直接传输，空闲到点抛超时'
from __future__ import annotations
from collections.abc import Callable as 可调用
from dataclasses import dataclass as 数据类
from typing import TYPE_CHECKING as 仅类型检查
from json import loads as 解码
lazy from requests import request as 发送请求#线路请求的唯一发出口，别名与 文件仓 一致
from ...llm import 语言模型错误
from ...llm import 语言模型适配器,归属工具,适配器准备
from ....工具.超时 import 空闲看门狗句柄,超时取值工具
from ..模型与定价.模型信息 import 模型信息工具
from ..文件与上传.文件仓 import 深求文件仓
from ..模型与定价.消息接口 import 消息文件测试通道,消息工具变更测试通道,消息接口工具
from ..异常 import 文件解析失败
from ..文件与上传.请求文件 import 请求文件
from ..文件与上传.文件接口 import 文件连接
from .请求扩展 import 请求扩展工具
from ..模型与定价.图片 import 图片准备工具
from ..模型与定价.请求定价 import 深求图片请求定价,请求图定价器
from .序列化 import 消息序列化器
from .事件流 import 事件流解析器
from .翻译 import 消息流翻译器
from .传输 import 提供方错误工具
if 仅类型检查:
    from ...llm import 普通重试政策,始终重试政策

__all__=('深求适配器',)

@数据类(frozen=True)
class 回放降级细节:
    '回放不可用时交给插件的路由与原因'
    提供方:str
    模型:str
    原因:str

@数据类(frozen=True)
class 扩展省略细节:
    '扩展字段序列化失败时交给插件的路由、字段与错误'
    提供方:str
    模型:str
    字段:list
    错误:object

@数据类(frozen=True)
class 扩展未接纳细节:
    '扩展接纳失败时交给插件的路由与错误'
    提供方:str
    模型:str
    错误:object

class 深求适配器(语言模型适配器):
    '使用 Messages 内容与原生思考回放的 DeepSeek 提供方'
    def __init__(自身,配置:dict):
        '保存插件拥有的操作局部解析钩子'
        自身.配置=配置
        if '解析文件仓' in 配置:
            自身.文件仓=配置['解析文件仓']()
        else:
            自身.文件仓=深求文件仓()

    def 选项(自身)->dict:
        '当前一代连接事实'
        return 自身.配置['选项']()

    def 图片访问(自身,引用:dict)->dict|None:
        '解析当前执行世界里的图片访问'
        附件=自身.配置['解析附件']() if '解析附件' in 自身.配置 else None
        if 附件 is None:
            return None
        if '解析图片访问' not in 自身.配置:
            return None
        return 自身.配置['解析图片访问'](附件,引用)

    def 提供方简介(自身,提供方:str)->dict:
        '提供方展示'
        展示名=自身.配置['提供方名'] if '提供方名' in 自身.配置 else None
        return {'id':提供方,'name':'DeepSeek' if 展示名 is None else 展示名}

    def 提供方重试政策(自身,提供方:str)->普通重试政策|始终重试政策:
        '提供方政策'
        return 自身.选项()['retryPolicy']

    def 列出模型(自身,提供方:str)->list:
        '建议目录；有发现钩子时由插件决定，缺凭证则可以返回空'
        if '发现模型' in 自身.配置:
            return 自身.配置['发现模型'](提供方)
        连接=自身.选项()
        return [模型信息工具.目录模型信息(提供方,模型) for 模型 in 连接['models']]

    def 解析模型(自身,提供方:str,模型:str)->dict:
        '解析精确模型'
        return 模型信息工具.模型信息(自身.选项(),提供方,模型)

    def 图片请求定价(自身,提供方:str,模型:str)->dict:
        '图请求定价'
        return 深求图片请求定价(自身.选项(),模型,自身.图片访问)

    def 图像请求目标(自身,提供方:str,模型:str,图像:dict)->object:
        '这一模型的这一张源图的请求目标'
        条目=请求图定价器.找目录条目(自身.选项(),模型)
        if 条目 is None:
            raise 语言模型错误(f'DeepSeek 模型 "{模型}" 没有声明图片投影','UNKNOWN_MODEL')
        return 请求图定价器.解析目标(条目,图像)

    def 准备调用(自身,提供方:str,模型:str)->适配器准备:
        '把元数据与派发绑到同一代'
        连接=自身.选项()

        def 本代流(选项:dict)->object:
            '用本代连接发流'
            return 自身.生成(选项,连接)
        return 适配器准备(模型信息工具.模型信息(连接,提供方,模型),本代流)

    def 流式(自身,选项:dict)->object:
        '流式调用'
        return 自身.生成(选项,自身.选项())

    def 生成(自身,选项:dict,连接:dict):
        '看门狗包裹的 Messages 流。空闲到点抛超时'
        看门狗=空闲看门狗句柄.建立看门狗(连接['streamIdleTimeoutMs'],'MESSAGES_IDLE')
        迭代=自身.请求(选项,连接,看门狗.刷新活动时刻)
        try:
            while True:
                下一步=看门狗.取下一块(迭代)
                if 下一步['done']:
                    return
                yield 下一步['value']
        except Exception as 错误:
            if 超时取值工具.取超时原因(错误,'MESSAGES_IDLE') is not None or 超时取值工具.取超时原因(看门狗,'MESSAGES_IDLE') is not None:
                raise 语言模型错误('DeepSeek 消息流空闲超时','TIMEOUT',{'cause':错误})
            if 超时取值工具.取超时原因(错误) is not None:
                raise 错误
            if isinstance(错误,语言模型错误):
                raise 错误
            #这条兜底必须自带底层类型与内容：失败事实只留 message 与 code，cause 折进事实时会丢
            raise 语言模型错误(
                'DeepSeek 消息传输失败（'+type(错误).__name__+'：'+str(错误)+'）',
                'TRANSPORT',{'cause':错误})
        finally:
            看门狗.释放()
            try:
                迭代.close()
            except Exception:
                pass#流已经结束或已经抛出失败；关闭时的异常不能顶替原结局

    def 解析文件头(自身,连接:dict,鉴权:dict|None)->文件连接:
        '按鉴权钩子解析密钥快照'
        if 鉴权 is None:
            账号令牌=自身.配置['解析账号令牌'](连接) if '解析账号令牌' in 自身.配置 else None
            密钥=账号令牌 if 账号令牌 is not None else 自身.配置['解析接口密钥'](连接)
            return 文件连接(连接['baseURL'],密钥,账号令牌 is not None)
        密钥=鉴权['headers'].get('x-api-key') or 鉴权['headers'].get('x-dsh-auth-token')
        return 文件连接(连接['baseURL'],密钥,'x-dsh-auth-token' in 鉴权['headers'])

    def 回放降级回调(自身,选项:dict)->可调用|None:
        '没有插件钩子时交 None'
        if '回放降级' not in 自身.配置:
            return None

        def 降级(原因:str):
            '回放降级'
            自身.配置['回放降级'](回放降级细节(选项['provider'],选项['model'],原因))
        return 降级

    def 组装请求体(自身,选项:dict,连接:dict,历史:list,版本:dict,文件标识表:dict|None)->dict:
        '序列化一次完整请求，回放降级交给插件'
        序列化器=消息序列化器(
            选项,连接,历史,版本,自身.图片访问,自身.回放降级回调(选项),文件标识表)
        return 序列化器.组装()

    def 组请求头(自身,线路请求体:dict,文件标识表:dict|None,会话号:str|None,用途:str|None,文件头:文件连接,鉴权:dict|None)->dict:
        '组出这条请求的线协议头'
        请求头映射=dict(归属工具.归属头())
        请求头映射['content-type']='application/json'
        请求头映射['accept']='text/event-stream'
        if 鉴权 is not None:
            请求头映射.update(鉴权['headers'])
        elif 文件头.账号凭证:
            请求头映射['x-dsh-auth-token']=文件头.密钥
        else:
            请求头映射['x-api-key']=文件头.密钥
        请求头映射['anthropic-version']='2023-06-01'
        测试通道=[]
        if 文件标识表 is not None and len(文件标识表)>0:
            测试通道.append(消息文件测试通道)
        有工具变更=any(
            any(内容块.get('type') in ('tool_addition','tool_removal') for 内容块 in 消息.get('content') or [])
            for 消息 in 线路请求体['messages']
        )
        if 有工具变更:
            测试通道.append(消息工具变更测试通道)
        if len(测试通道)>0:
            请求头映射['anthropic-beta']=','.join(测试通道)
        请求头映射['x-deepseek-harness-user-id']=自身.配置['解析用户标识']()
        if 会话号 is not None:
            请求头映射['x-deepseek-harness-session-id']=会话号
        if 用途=='compaction':
            请求头映射['x-deepseek-harness-compact']='1'
        return 请求头映射

    def 请求(自身,选项:dict,连接:dict,活动:可调用):
        '一次 Messages 请求，必要时回退内联图'
        附件=自身.配置['解析附件']() if '解析附件' in 自身.配置 else None
        消息列表,版本=图片准备工具.准备(选项['messages'],连接,选项['model'],附件,自身.图片访问)
        鉴权=自身.配置['解析鉴权'](连接) if '解析鉴权' in 自身.配置 else None
        文件头=自身.解析文件头(连接,鉴权)
        try:
            yield from 自身.请求体(选项,连接,活动,消息列表,版本,文件头,鉴权)
        except Exception as 错误:
            映射器=鉴权['onRequestError'] if 鉴权 is not None and 'onRequestError' in 鉴权 else None
            if 映射器 is not None:
                try:
                    映射=映射器(错误)
                except Exception:
                    raise 错误
                raise 映射
            raise

    def 请求体(自身,选项:dict,连接:dict,活动:可调用,消息列表:list,版本:dict,文件头:文件连接,鉴权:dict|None):
        '一次 Messages 请求，必要时回退内联图'
        文件=请求文件(自身.文件仓,文件头,连接['filePolicy'],连接['filesApiTimeoutMs'],活动)
        内联=False
        while True:
            文件.开始尝试()
            文件标识表=None
            if not 内联:
                try:
                    文件标识表=图片准备工具.解析文件标识(消息列表,版本,文件)
                except 文件解析失败:
                    内联=True
                    continue
            历史=图片准备工具.内联(消息列表,版本,连接) if 内联 else 消息列表
            线路请求体=自身.组装请求体(选项,连接,历史,版本,文件标识表)
            会话号=str(选项['sessionId']) if 'sessionId' in 选项 and 选项['sessionId'] is not None else None
            用途=选项['purpose'] if 'purpose' in 选项 else None
            扩展选项={}
            if 会话号 is not None:
                扩展选项['sessionId']=会话号
            if 用途 is not None:
                扩展选项['purpose']=用途

            def 扩展被省略(字段列表:list,错误:object):
                '序列化失败则省略扩展字段'
                if '扩展被省略' in 自身.配置:
                    自身.配置['扩展被省略'](扩展省略细节(选项['provider'],选项['model'],字段列表,错误))

            def 扩展未接纳(错误:object):
                'HTTP 成功后接纳失败只报告'
                if '扩展未接纳' in 自身.配置:
                    自身.配置['扩展未接纳'](扩展未接纳细节(选项['provider'],选项['model'],错误))
            扩展=请求扩展工具.准备(线路请求体,扩展选项,自身.配置['准备扩展'],扩展被省略,扩展未接纳)
            请求头映射=自身.组请求头(线路请求体,文件标识表,会话号,用途,文件头,鉴权)
            响应=发送请求(
                'POST',消息接口工具.消息接口根(连接['baseURL'])+'/messages',
                headers=请求头映射,data=扩展.载荷,stream=True,allow_redirects=False,timeout=None)
            if 响应.status_code<200 or 响应.status_code>=300:
                文本=响应.text
                原始=None
                try:
                    原始=解码(文本)
                except Exception:
                    #非 JSON 正文仍按传输失败分类，原文留给原因链
                    原始=None
                详情=提供方错误工具.详情(原始)
                if 文件.重试(详情):
                    continue
                失败=提供方错误工具.分类(原始,响应.status_code,响应.headers)
                消息=文件.错误消息(响应.status_code,失败.message,详情)
                失败信息=dict(失败.failure)
                失败信息['cause']=RuntimeError(文本)
                raise 语言模型错误(消息,失败.code,失败信息)
            扩展.接纳()
            if 响应.raw is None:
                raise 语言模型错误('DeepSeek 消息响应没有正文','EMPTY_RESPONSE')
            yield from 消息流翻译器(选项['model']).翻译(事件流解析器.解析(响应,活动))
            return
