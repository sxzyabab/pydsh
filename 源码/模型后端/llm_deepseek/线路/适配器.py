'DeepSeek Messages 直接传输，空闲到点抛超时'
from dataclasses import dataclass as 数据类
from json import loads as 解码
from requests import request as 发请求
from ...llm import 语言模型错误 as 大模型错误
from ...llm import 大模型适配器,归属头,适配器准备
from ....工具.超时 import 空闲看门狗,取超时
from ..模型与定价.模型信息 import 目录模型信息,模型信息
from ..文件与上传.文件仓 import 深求文件仓
from ..模型与定价.消息接口 import 消息文件测试通道,消息工具变更测试通道,消息接口根
from ..异常 import 文件解析失败
from ..文件与上传.请求文件 import 请求文件
from .请求扩展 import 准备请求扩展
from ..模型与定价.图片 import 图片定价,内联图片,准备文件标识,准备图片
from .序列化 import 序列化
from .事件流 import 解析sse
from .翻译 import 翻译
from .传输 import 提供方错误,提供方错误详情

@数据类(frozen=True)
class 文件连接:
    'Files 客户端用的端点、密钥，以及密钥是否走账号令牌'
    基址:str
    密钥:object
    账号凭证:bool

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

__all__=('深求适配器',)

class 深求适配器(大模型适配器):
    '使用 Messages 内容与原生思考回放的 DeepSeek 提供方'
    def __init__(自身,配置):
        '保存插件拥有的操作局部解析钩子'
        自身.配置=配置
        if '解析文件仓' in 配置:
            自身.文件仓=配置['解析文件仓']()
        else:
            自身.文件仓=深求文件仓()

    def 图片访问(自身,引用):
        '解析当前执行世界里的图片访问'
        附件=自身.配置['解析附件']() if '解析附件' in 自身.配置 else None
        if 附件 is None:
            return None
        if '解析图片访问' not in 自身.配置:
            return None
        return 自身.配置['解析图片访问'](附件,引用)

    def 提供方简介(自身,提供方):
        '提供方展示'
        展示名=自身.配置['提供方名'] if '提供方名' in 自身.配置 and 自身.配置['提供方名'] is not None else 'DeepSeek'
        return {'id':提供方,'name':展示名}

    def 提供方重试政策(自身,提供方):
        '提供方政策'
        return 自身.配置['选项']()['retryPolicy']

    def 列出模型(自身,提供方):
        '建议目录；有发现钩子时由插件决定，缺凭证则可以返回空'
        if '发现模型' in 自身.配置:
            return 自身.配置['发现模型'](提供方)
        连接=自身.配置['选项']()
        return [目录模型信息(提供方,模型) for 模型 in 连接['models']]

    def 解析模型(自身,提供方,模型):
        '解析精确模型'
        return 模型信息(自身.配置['选项'](),提供方,模型)

    def 图片请求定价(自身,提供方,模型):
        '图请求定价'
        return 图片定价(自身.配置['选项'](),模型,自身.图片访问)

    def 准备调用(自身,提供方,模型):
        '把元数据与派发绑到同一代'
        连接=自身.配置['选项']()
        def 本代流(选项):
            '用本代连接发流'
            return 自身.生成(选项,连接)
        return 适配器准备(模型信息(连接,提供方,模型),本代流)

    def 流式(自身,选项):
        '流式调用'
        return 自身.生成(选项,自身.配置['选项']())

    def 生成(自身,选项,连接):
        '看门狗包裹的 Messages 流。空闲到点抛超时'
        看门狗=空闲看门狗(连接['streamIdleTimeoutMs'],'MESSAGES_IDLE')
        迭代=自身.请求(选项,连接,看门狗.刷新活动时刻)
        try:
            while True:
                下一步=看门狗.取下一块(迭代)
                if 下一步['done']:
                    return
                yield 下一步['value']
        except Exception as 错误:
            if 取超时(错误,'MESSAGES_IDLE') is not None or 取超时(看门狗,'MESSAGES_IDLE') is not None:
                raise 大模型错误('DeepSeek 消息流空闲超时','TIMEOUT',{'cause':错误})
            if 取超时(错误) is not None:
                raise 错误
            if isinstance(错误,大模型错误):
                raise 错误
            #这条兜底必须自带底层类型与内容：失败事实只留 message 与 code，cause 折进事实时会丢
            raise 大模型错误(
                'DeepSeek 消息传输失败（'+type(错误).__name__+'：'+str(错误)+'）',
                'TRANSPORT',{'cause':错误})
        finally:
            看门狗.释放()
            try:
                迭代.close()
            except Exception:
                pass#流已经结束或已经抛出失败；关闭时的异常不能顶替原结局

    def 请求(自身,选项,连接,活动):
        '一次 Messages 请求，必要时回退内联图'
        附件=自身.配置['解析附件']() if '解析附件' in 自身.配置 else None
        消息列表,版本=准备图片(选项['messages'],连接,选项['model'],附件,自身.图片访问)
        鉴权=自身.配置['解析鉴权'](连接) if '解析鉴权' in 自身.配置 else None
        if 鉴权 is None:
            账号令牌=自身.配置['解析账号令牌'](连接) if '解析账号令牌' in 自身.配置 else None
            密钥=账号令牌 if 账号令牌 is not None else 自身.配置['解析接口密钥'](连接)
            文件头=文件连接(连接['baseURL'],密钥,账号令牌 is not None)
        else:
            账号令牌=None
            密钥=鉴权['headers'].get('x-api-key') or 鉴权['headers'].get('x-dsh-auth-token')
            文件头=文件连接(连接['baseURL'],密钥,'x-dsh-auth-token' in 鉴权['headers'])
        try:
            yield from 自身._请求体(选项,连接,活动,消息列表,版本,文件头,鉴权)
        except Exception as 错误:
            映射器=鉴权.get('onRequestError') if 鉴权 is not None else None
            if 映射器 is not None:
                try:
                    映射=映射器(错误)
                except Exception:
                    raise 错误
                raise 映射
            raise

    def _请求体(自身,选项,连接,活动,消息列表,版本,文件头,鉴权):
        '一次 Messages 请求，必要时回退内联图'
        文件=请求文件(自身.文件仓,{'baseURL':文件头.基址,'apiKey':文件头.密钥,'accountCredential':文件头.账号凭证},连接['filePolicy'],连接['filesApiTimeoutMs'],活动)
        内联=False
        while True:
            文件.开始尝试()
            文件标识表=None
            if not 内联:
                try:
                    文件标识表=准备文件标识(消息列表,版本,文件)
                except 文件解析失败:
                    内联=True
                    continue
            历史=内联图片(消息列表,版本,连接) if 内联 else 消息列表
            def 降级(原因):
                '回放降级'
                if '回放降级' in 自身.配置:
                    自身.配置['回放降级'](回放降级细节(选项['provider'],选项['model'],原因))
            请求体=序列化(选项,连接,历史,版本,自身.图片访问,降级,文件标识表)
            会话号=str(选项['sessionId']) if 'sessionId' in 选项 and 选项['sessionId'] is not None else None
            用途=选项['purpose'] if 'purpose' in 选项 else None
            扩展选项={}
            if 会话号 is not None:
                扩展选项['sessionId']=会话号
            if 用途 is not None:
                扩展选项['purpose']=用途
            def 扩展被省略(字段列表,错误):
                '序列化失败则省略扩展字段'
                if '扩展被省略' in 自身.配置:
                    自身.配置['扩展被省略'](扩展省略细节(选项['provider'],选项['model'],字段列表,错误))
            def 扩展未接纳(错误):
                'HTTP 成功后接纳失败只报告'
                if '扩展未接纳' in 自身.配置:
                    自身.配置['扩展未接纳'](扩展未接纳细节(选项['provider'],选项['model'],错误))
            扩展=准备请求扩展(请求体,扩展选项,自身.配置['准备扩展'],扩展被省略,扩展未接纳)
            请求头映射=dict(归属头())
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
            if any(any(内容块.get('type') in ('tool_addition','tool_removal') for 内容块 in 消息.get('content') or []) for 消息 in 请求体['messages']):
                测试通道.append(消息工具变更测试通道)
            if len(测试通道)>0:
                请求头映射['anthropic-beta']=','.join(测试通道)
            请求头映射['x-deepseek-harness-user-id']=自身.配置['解析用户标识']()
            if 会话号 is not None:
                请求头映射['x-deepseek-harness-session-id']=会话号
            if 用途=='compaction':
                请求头映射['x-deepseek-harness-compact']='1'
            响应=发请求('POST',消息接口根(连接['baseURL'])+'/messages',headers=请求头映射,data=扩展.载荷,stream=True,allow_redirects=False,timeout=None)
            if 响应.status_code<200 or 响应.status_code>=300:
                文本=响应.text
                原始=None
                try:
                    原始=解码(文本)
                except Exception:
                    #非 JSON 正文仍按传输失败分类，原文留给原因链
                    原始=None
                详情=提供方错误详情(原始)
                if 文件.重试(详情):
                    continue
                失败=提供方错误(原始,响应.status_code,响应.headers)
                消息=文件.错误消息(响应.status_code,失败['message'],详情)
                失败信息=dict(失败['failure']) if 'failure' in 失败 else {}
                失败信息['cause']=RuntimeError(文本)
                raise 大模型错误(消息,失败['code'],失败信息)
            扩展.接纳()
            if 响应.raw is None:
                raise 大模型错误('DeepSeek 消息响应没有正文','EMPTY_RESPONSE')
            yield from 翻译(解析sse(响应,活动),选项['model'])
            return
