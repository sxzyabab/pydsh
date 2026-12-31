'pi-ai 适配器：把一条已解析路由绑到同一代模型集合与派爱流'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from .. import llm
lazy from ..llm import 语言模型错误,无适配器
lazy from ...附件.附件 import 请求投影工具,图像请求目标
lazy from ...工具.超时 import 空闲看门狗句柄,超时取值工具
lazy from .上下文 import 上下文工具,图片转换上下文,请求图预算
lazy from .配置 import 路由表
lazy from .流 import 流工具
lazy from .模型 import 模型工具
if 仅类型检查:
    from ..llm import 普通重试政策,始终重试政策,适配器准备
    from .配置 import 已解析路由

@数据类(frozen=True)
class 配置快照:
    '一代已解析路由表与派爱模型集合'
    配置表:路由表
    模型集合:object

@数据类(frozen=True)
class 回放降级细节:
    '回放不可用时交给插件的路由与原因'
    提供方:str
    模型:str
    原因:str

@数据类(frozen=True)
class 图片价格:
    '一张请求图的视觉令牌与模型可见文本'
    视觉令牌:int
    文本:str

    def 成字典(自身)->dict:
        '交给 token 计量方的价格字典'
        return {'visualTokens':自身.视觉令牌,'text':自身.文本}

__all__=(
    '派爱适配器','适配器工具','配置快照','回放降级细节','图片价格','流空闲超时码',
)#仅中文公开名

流空闲超时码='LLM_STREAM_IDLE_TIMEOUT'
人择工具占位={
    'name':'DeferredToolPlaceholder',
    'description':'保留占位，用来维持推迟加载的工具仍处于活动状态；不要调用此工具。',
    'parameters':{'type':'object','properties':{}},
}#Anthropic 全推迟工具时的初始活跃声明
每张图视觉令牌=1372#派爱对一张请求图的固定估算，与尺寸和字节无关；取自派爱估算器对空 PNG 的返回值

class 适配器工具:
    '派爱适配器与运行时之间的纯转换：流选项、思考档、展示信息与请求头'
    @staticmethod
    def 配置流选项(配置项:已解析路由,推理:object,密钥:object)->dict:
        '把一条已解析路由的流旋钮拷进 pi-ai 的共用选项词表'
        启用推理=None if 推理=='off' else 推理#off 映射为省略
        选项={'maxRetries':0}#适配器内不再试
        if 密钥 is not None:#有密钥才带 apiKey，省略则交给 pi-ai 环境发现
            选项['apiKey']=密钥
        if 启用推理 is not None:
            选项['reasoning']=启用推理
        if 配置项.思考预算 is not None:
            选项['thinkingBudgets']=dict(配置项.思考预算)
        if 配置项.缓存保留 is not None:
            选项['cacheRetention']=配置项.缓存保留
        if 配置项.传输 is not None:
            选项['transport']=配置项.传输
        if 配置项.超时毫秒 is not None:
            选项['timeoutMs']=配置项.超时毫秒
        if 配置项.连接超时毫秒 is not None:
            选项['websocketConnectTimeoutMs']=配置项.连接超时毫秒
        return 选项

    @staticmethod
    def 可描述思考档位(模型:object,力度:object)->object:
        '本精确模型实际能接受的配置默认，用于描述它'
        if 力度 is None:
            return None
        for 档位 in 模型工具.取受支持思考档(模型):
            if 档位==力度:
                return 力度
        return None

    @classmethod
    def 解析思考档位(类,模型:object,力度:object)->object:
        '校验显式的力度，不把不支持的档位钳到邻近档'
        if 力度 is None or 类.可描述思考档位(模型,力度) is not None:
            return 力度
        raise 语言模型错误(
            f'提供方 "{模型.provider}" 的模型 "{模型.id}" 不支持推理力度 "{力度}"',
            'UNSUPPORTED_REASONING_EFFORT',
        )

    @staticmethod
    def 推理信息(模型:object,默认档位:object)->dict:
        '一个模型的可选推理力度，或什么都没有'
        推理=模型.reasoning
        if 推理 is False or 推理 is None:#非推理模型不提供力度控件
            return {}
        力度列表=[]
        for 档位 in 模型工具.取受支持思考档(模型):
            力度列表.append({
                'id':llm.标识构造工具.推理力度标识(档位),
                'name':档位[0].upper()+档位[1:],#首字母大写展示名
            })
        推理块={'efforts':力度列表}
        if 默认档位 is not None:
            推理块['defaultEffort']=llm.标识构造工具.推理力度标识(默认档位)
        return {'reasoning':推理块}

    @staticmethod
    def 请求头(部署头:object)->dict:
        '合并部署头，同时去掉大小写不敏感的归属碰撞'
        归属=llm.归属工具.归属头()
        保留=set()
        for 头名 in 归属:
            保留.add(头名.lower())
        合并={}
        for 头名,头值 in (部署头 or ()):
            if 头名.lower() not in 保留:
                合并[头名]=头值
        合并.update(归属)
        return 合并

class 派爱适配器(llm.语言模型适配器):
    '派爱后端的多提供方适配器'
    def __init__(自身,配置:dict):
        '保存插件钩子。配置可含 auth（凭证仓+认证上下文）'
        llm.语言模型适配器.__init__(自身)
        自身.配置=配置
        自身.快照=None

    def 当前(自身)->配置快照:
        '当前配置的快照'
        配置表=自身.配置['profiles']()
        if 自身.快照 is not None and 自身.快照.配置表 is 配置表:#同一份配置对象则复用模型集合
            return 自身.快照
        认证=自身.配置['auth'] if 'auth' in 自身.配置 else None
        模型集合=模型工具.创建模型集(认证) if 认证 is not None else 模型工具.创建模型集()
        for 配置项 in 配置表.路由:#每条已解析路由挂上它的 pi-ai 提供方
            if 配置项.派爱提供方 is not None:
                模型集合.setProvider(配置项.派爱提供方)
        自身.快照=配置快照(配置表,模型集合)
        return 自身.快照

    @staticmethod
    def 配置于(快照:配置快照,提供方:str)->已解析路由:
        '一份快照里一条路由的配置，或不拥有该路由的失败'
        配置项=快照.配置表.取(提供方)
        if 配置项 is None:
            raise 无适配器(f'派爱适配器不拥有提供方 "{提供方}"')
        return 配置项

    @classmethod
    def 模型于(类,快照:配置快照,提供方:str,模型:str)->object:
        '一份快照里一对精确路由/模型的已配置描述符'
        配置项=类.配置于(快照,提供方)
        失败=配置项.错误于(模型)
        #模型没有单独诊断、路由也不可服务时，改用目录错误
        if 失败 is None and 配置项.派爱提供方 is None:
            失败=配置项.目录错误
        if 失败 is not None:
            raise 语言模型错误(失败,'INVALID_CONFIG')
        已解析=快照.模型集合.getModel(提供方,模型)
        if 已解析 is None:#路由有了但集合里没有这个模型
            raise 语言模型错误(f'提供方 "{提供方}" 没有已配置的模型 "{模型}"','UNKNOWN_MODEL')
        return 已解析

    def 提供方简介(自身,提供方:str)->dict:
        '提供方展示'
        配置项=自身.当前().配置表.取(提供方)
        名字=提供方 if 配置项 is None else 配置项.展示名
        return {'id':提供方,'name':名字}

    def 提供方重试政策(自身,提供方:str)->普通重试政策|始终重试政策|None:
        '提供方政策'
        配置项=自身.当前().配置表.取(提供方)
        return None if 配置项 is None else 配置项.重试政策

    def 图像请求目标(自身,提供方:str,模型:str,图像:dict)->object:
        '一条 pi 路由对一张源图的请求目标；pi 没有单独软目标，两者都等于字节上限'
        配置项=自身.配置于(自身.当前(),提供方)
        几何=请求投影工具.请求图像尺寸(图像['width'],图像['height'],配置项.请求图像素预算)
        return 图像请求目标(几何.宽度,几何.高度,配置项.请求图最大字节,配置项.请求图最大字节)

    def 图片请求定价(自身,提供方:str,模型:str)->dict|None:
        '按序给每张请求图定价；模型不在快照里则声明无'
        快照=自身.当前()
        已解析=快照.模型集合.getModel(提供方,模型)
        if 已解析 is None:
            return None
        配置项=自身.配置于(快照,提供方)

        def 计价(图像列表:list)->list:
            '按出现顺序计价；只文本模型与卸载图按占位文本计零'
            解析附件=自身.配置['resolveAttachments'] if 'resolveAttachments' in 自身.配置 else None
            附件=None if 解析附件 is None else 解析附件()
            解析访问=自身.配置['resolveImageAccess'] if 'resolveImageAccess' in 自身.配置 else None

            def 访问(引用:dict)->dict|None:
                '一张图的执行世界访问；没有附件服务或解析钩子则无'
                if 附件 is None or 解析访问 is None:
                    return None
                return 解析访问(附件,引用)
            return [自身.图价(配置项,已解析,项,访问).成字典() for 项 in 图像列表]
        return {'priceImages':计价}

    @staticmethod
    def 图价(配置项:已解析路由,已解析:object,图像项:dict,访问:可调用)->图片价格:
        '一张请求图的价格：保留图按路由目标给视觉令牌，其余给占位文本'
        引用=图像项['attachment']
        if 'image' not in 已解析.input:
            return 图片价格(0,llm.附件引用工具.仅文本图片文案(引用))
        if 图像项.get('offloaded') is True:
            return 图片价格(0,llm.附件引用工具.卸载图片文案(引用,访问(引用)))
        几何=请求投影工具.请求图像尺寸(引用['width'],引用['height'],配置项.请求图像素预算)
        目标=图像请求目标(几何.宽度,几何.高度,配置项.请求图最大字节,配置项.请求图最大字节)
        return 图片价格(每张图视觉令牌,llm.附件引用工具.请求图片句柄文案(引用,目标,访问(引用)))

    def 列出模型(自身,提供方:str)->list:
        '建议目录'
        快照=自身.当前()
        自身.配置于(快照,提供方)
        结果=[]
        for 模型 in 快照.模型集合.getModels(提供方):
            结果.append({
                'provider':提供方,
                'id':模型.id,
                'name':模型.name,
                'inputModalities':list(模型.input),
            })
        return 结果

    def 解析模型(自身,提供方:str,模型:str)->dict:
        '解析精确模型'
        return 自身.按快照解析模型(自身.当前(),提供方,模型)

    def 按快照解析模型(自身,快照:配置快照,提供方:str,模型:str)->dict:
        '在一份已捕获快照上解析精确模型'
        配置项=自身.配置于(快照,提供方)
        已解析模型=自身.模型于(快照,提供方,模型)
        默认档位=适配器工具.可描述思考档位(已解析模型,配置项.推理档位)
        配置上限=配置项.上限于(模型)
        信息={
            'provider':提供方,
            'id':模型,
            'name':已解析模型.name,
            'inputModalities':list(已解析模型.input),
            'context':{'contextWindow':已解析模型.contextWindow},
        }
        #档位由目录条目给出；pi-ai 模型对象本身不带这两项
        智力=配置项.档位于(模型,'intelligence')
        if 智力 is not None:
            信息['intelligence']=智力
        价位=配置项.档位于(模型,'priceTier')
        if 价位 is not None:
            信息['priceTier']=价位
        if 配置上限 is not None:#配置显式写了按次上限才带 defaultMaxTokens
            信息['defaultMaxTokens']=配置上限
        信息.update(适配器工具.推理信息(已解析模型,默认档位))
        信息.update(模型工具.对话更新(已解析模型))
        return 信息

    def 准备调用(自身,提供方:str,模型:str)->适配器准备:
        '把精确模型元数据与最终派发绑到同一代适配器快照'
        快照=自身.当前()

        def 流出(选项:dict)->object:
            '经捕获快照流出'
            return 自身.带快照流出(选项,快照)
        return llm.适配器准备(自身.按快照解析模型(快照,提供方,模型),流出)

    def 流式(自身,选项:dict)->object:
        '流式调用'
        return 自身.带快照流出(选项,自身.当前())

    def 带快照流出(自身,选项:dict,快照:配置快照):
        '在一份已捕获快照下流式调用'
        停止=选项['stop'] if 'stop' in 选项 else None
        if 停止 is not None:#本后端不支持 GenerateOptions.stop
            raise 语言模型错误('llm-pi-ai 不支持停止序列','UNSUPPORTED_OPTION')
        提供方=选项['provider']
        模型标识=选项['model']
        配置项=自身.配置于(快照,提供方)
        模型=自身.模型于(快照,提供方,模型标识)
        更新=模型工具.对话更新(模型)
        工具=选项.get('tools') or []
        有工具变更=False
        for 消息 in 选项.get('messages') or []:
            if 消息.get('role')!='developer':
                continue
            for 内容块 in 消息.get('content') or []:
                if 内容块.get('type')=='tool-addition' or 内容块.get('type')=='tool-removal':
                    有工具变更=True
                    break
            if 有工具变更:
                break
        全部推迟=all(工具项.get('deferLoading') is True for 工具项 in 工具)#空列表也算全部推迟
        请求=选项
        if getattr(模型,'api',None)=='anthropic-messages' and 更新.get('toolUpdate')=='in-history' and 全部推迟 and 有工具变更:#Anthropic 拒绝没有初始活跃声明的工具表
            请求={**选项,'tools':[人择工具占位,*工具]}
        请求力度=请求['reasoningEffort'] if 'reasoningEffort' in 请求 else None
        if 请求力度 is None:
            请求力度=配置项.推理档位
        推理=适配器工具.解析思考档位(模型,请求力度)
        密钥=自身.配置['resolveApiKey'](提供方,配置项)
        空闲超时毫秒=配置项.空闲超时毫秒
        看门狗=空闲看门狗句柄.建立看门狗(空闲超时毫秒,流空闲超时码)#空闲到点抛超时原因
        #打开上游并消费翻译后的流
        try:
            对话=选项['messages']
            含图片=False
            for 消息 in 对话:
                内容=消息.get('content') or []
                if llm.内容投影工具.内容含图片(内容):
                    含图片=True
                    break
            输入=模型.input
            if 含图片 and 'image' not in 输入:
                raise 语言模型错误(f'模型 "{模型.id}" 不接受图片输入','UNSUPPORTED_CONTENT')
            图片上下文=自身.图片转换(配置项,含图片)

            def 回放降级(原因:str):
                '把不可用回放降级通知插件'
                钩子=自身.配置['onReplayDegrade'] if 'onReplayDegrade' in 自身.配置 else None
                if 钩子 is not None:
                    钩子(回放降级细节(提供方,模型标识,原因))
            上下文=上下文工具.转派(请求,图片上下文,回放降级)
            流选项=适配器工具.配置流选项(配置项,推理,密钥)
            温度=选项['temperature'] if 'temperature' in 选项 else None
            if 温度 is not None:#请求给了温度才带上；0 是合法温度，不得当缺席
                流选项['temperature']=温度
            上限=选项['maxTokens'] if 'maxTokens' in 选项 else None
            if 上限 is not None:#请求给了上限才带上；0 是合法上限，不得当缺席
                流选项['maxTokens']=上限
            会话=选项['sessionId'] if 'sessionId' in 选项 else None
            if 会话 is not None:
                流选项['sessionId']=str(会话)
            流选项['headers']=适配器工具.请求头(配置项.头表)
            窗口=模型.contextWindow
            事件=快照.模型集合.streamSimple(模型,上下文,流选项)
            翻译=流工具.转流块(事件,窗口,模型标识)
            迭代器=iter(翻译)
            耗尽=False
            try:
                while True:
                    结果=看门狗.取下一块(迭代器)
                    if 结果['done']:
                        耗尽=True
                        return
                    yield 结果['value']
            finally:
                #消费未走完则关掉翻译生成器
                if not 耗尽:
                    try:
                        翻译.close()
                    except Exception:#关闭生成器可能抛 GeneratorExit
                        pass
        except Exception as 错误:#打开或消费流契约未收窄抛出类型
            if 超时取值工具.取超时原因(错误,流空闲超时码) is not None or 超时取值工具.取超时原因(看门狗,流空闲超时码) is not None:#空闲超时优先于其它失败
                raise 语言模型错误(f'派爱流空闲超过 {空闲超时毫秒} 毫秒','TIMEOUT',{'cause':错误})
            raise 错误
        finally:
            看门狗.释放()

    def 图片转换(自身,配置项:已解析路由,含图片:bool)->图片转换上下文|None:
        '带图请求要的附件、访问解析与预算；不需要图则 None'
        if not 含图片:
            return None
        解析附件=自身.配置['resolveAttachments'] if 'resolveAttachments' in 自身.配置 else None
        附件=None if 解析附件 is None else 解析附件()
        if 附件 is None:
            raise 语言模型错误('图片输入需要持久附件服务','UNSUPPORTED_CONTENT')

        def 访问引用(引用:dict)->dict|None:
            '解析一张图的执行世界访问'
            解析访问=自身.配置['resolveImageAccess'] if 'resolveImageAccess' in 自身.配置 else None
            if 解析访问 is None:
                return None
            return 解析访问(附件,引用)
        return 图片转换上下文(
            附件,
            访问引用,
            配置项.最大请求图字节,
            请求图预算(配置项.请求图像素预算,配置项.请求图最大字节),
        )
