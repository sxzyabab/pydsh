from dataclasses import dataclass as 数据类
from .. import llm
from ..llm import 语言模型错误 as 大模型错误,无适配器
import pi_ai#外部依赖胶水（pi-ai SDK）
from ...工具.超时 import 空闲看门狗,取超时
from .上下文 import 转派上下文,图片转换上下文,请求图预算
from .流 import 转流块
from .模型 import 创建模型集,取受支持思考档,对话更新

@数据类(frozen=True)
class 配置快照:
    '一代已解析路由表与派爱模型集合'
    配置表:object
    模型集合:object

@数据类(frozen=True)
class 回放降级细节:
    '回放不可用时交给插件的路由与原因'
    提供方:str
    模型:str
    原因:str

__all__=('派爱适配器','配置流选项','解析思考档位','推理信息','请求头','流空闲超时码')#仅中文公开名

流空闲超时码='LLM_STREAM_IDLE_TIMEOUT'
人择工具占位={
    'name':'DeferredToolPlaceholder',
    'description':'保留占位，用来维持推迟加载的工具仍处于活动状态；不要调用此工具。',
    'parameters':{'type':'object','properties':{}},
}#Anthropic 全推迟工具时的初始活跃声明

def 配置流选项(配置,推理,密钥):
    '把配置的流旋钮拷进 pi-ai 的共用选项词表'
    启用推理=None if 推理=='off' else 推理#off映射为省略
    选项={'maxRetries':0}#适配器内不再试
    if 密钥 is not None:#有密钥才带 apiKey，省略则交给 pi-ai 环境发现
        选项['apiKey']=密钥
    if 启用推理 is not None:
        选项['reasoning']=启用推理
    if 'thinkingBudgets' in 配置:
        选项['thinkingBudgets']=配置['thinkingBudgets']
    if 'cacheRetention' in 配置:
        选项['cacheRetention']=配置['cacheRetention']
    if 'transport' in 配置:
        选项['transport']=配置['transport']
    if 'timeoutMs' in 配置:
        选项['timeoutMs']=配置['timeoutMs']
    if 'websocketConnectTimeoutMs' in 配置:
        选项['websocketConnectTimeoutMs']=配置['websocketConnectTimeoutMs']
    return 选项

def 可描述思考档位(模型,力度):
    '本精确模型实际能接受的配置默认，用于描述它'
    if 力度 is None:
        return None
    受支持=取受支持思考档(模型)
    for 档位 in 受支持:
        if 档位==力度:
            return 力度
    return None

def 解析思考档位(模型,力度):
    '校验显式的力度，不把不支持的档位钳到邻近档'
    if 力度 is None or 可描述思考档位(模型,力度) is not None:
        return 力度
    raise 大模型错误(
        f'提供方 "{模型.provider}" 的模型 "{模型.id}" 不支持推理力度 "{力度}"',
        'UNSUPPORTED_REASONING_EFFORT',
    )

def 推理信息(模型,默认档位):
    '一个模型的可选推理力度，或什么都没有'
    推理=模型.reasoning
    if 推理 is False or 推理 is None:#非推理模型不提供力度控件
        return {}
    档位列表=取受支持思考档(模型)
    力度列表=[]
    for 档位 in 档位列表:
        力度列表.append({
            'id':llm.推理力度标识(档位),
            'name':档位[0].upper()+档位[1:],#首字母大写展示名
        })
    推理块={'efforts':力度列表}
    if 默认档位 is not None:
        推理块['defaultEffort']=llm.推理力度标识(默认档位)
    return {'reasoning':推理块}

def 请求头(部署头):
    '合并部署头，同时去掉大小写不敏感的归属碰撞'
    归属=llm.归属头()
    保留=set()
    for 头名 in 归属:
        保留.add(头名.lower())
    合并={}
    if 部署头 is None:
        部署头={}
    for 头名,头值 in 部署头.items():
        if 头名.lower() not in 保留:
            合并[头名]=头值
    合并.update(归属)
    return 合并

class 派爱适配器(llm.大模型适配器):
    '派爱后端的多提供方适配器'
    def __init__(自身,配置):
        '保存插件钩子。配置可含 auth（凭证仓+认证上下文）'
        llm.大模型适配器.__init__(自身)
        自身.配置=配置
        自身.快照=None
    def 当前(自身):
        '当前配置的快照'
        配置表=自身.配置['profiles']()
        if 自身.快照 is not None and 自身.快照.配置表 is 配置表:#同一份配置对象则复用模型集合
            return 自身.快照
        认证=自身.配置['auth'] if 'auth' in 自身.配置 else None
        模型集合=创建模型集(认证) if 认证 is not None else 创建模型集()
        for 配置项 in 配置表.values():#每条已解析路由挂上它的 pi-ai 提供方
            if 'piProvider' in 配置项 and 配置项['piProvider'] is not None:
                模型集合.setProvider(配置项['piProvider'])
        自身.快照=配置快照(配置表,模型集合)
        return 自身.快照
    def 配置于(自身,快照,提供方):
        '一份快照里一条路由的配置，或不拥有该路由的失败'
        配置项=快照.配置表[提供方] if 提供方 in 快照.配置表 else None
        if 配置项 is None:
            raise 无适配器(f'派爱适配器不拥有提供方 "{提供方}"')
        return 配置项
    def 模型于(自身,快照,提供方,模型):
        '一份快照里一对精确路由/模型的已配置描述符'
        配置项=自身.配置于(快照,提供方)
        模型错=配置项['modelErrors'] if 'modelErrors' in 配置项 else {}
        失败=模型错[模型] if 模型 in 模型错 else None
        #模型没有单独诊断、路由也不可服务时，改用目录错误
        if 失败 is None and ('piProvider' not in 配置项 or 配置项['piProvider'] is None):
            失败=配置项['catalogError'] if 'catalogError' in 配置项 else None
        if 失败 is not None:
            raise 大模型错误(失败,'INVALID_CONFIG')
        已解析=快照.模型集合.getModel(提供方,模型)
        if 已解析 is None:#路由有了但集合里没有这个模型
            raise 大模型错误(f'提供方 "{提供方}" 没有已配置的模型 "{模型}"','UNKNOWN_MODEL')
        return 已解析
    def 提供方简介(自身,提供方):
        '提供方展示'
        配置表=自身.当前().配置表
        配置项=配置表[提供方] if 提供方 in 配置表 else None
        if 配置项 is not None and 'displayName' in 配置项:
            名字=配置项['displayName']
        else:
            名字=提供方
        return {'id':提供方,'name':名字}
    def 提供方重试政策(自身,提供方):
        '提供方政策'
        配置表=自身.当前().配置表
        配置项=配置表[提供方] if 提供方 in 配置表 else None
        if 配置项 is None or 'retryPolicy' not in 配置项:
            return None
        return 配置项['retryPolicy']
    def 列出模型(自身,提供方):
        '建议目录'
        快照=自身.当前()
        自身.配置于(快照,提供方)
        结果=[]
        for 模型 in 快照.模型集合.getModels(提供方):
            输入=模型.input
            结果.append({
                'provider':提供方,
                'id':模型.id,
                'name':模型.name,
                'inputModalities':list(输入),
            })
        return 结果
    def 解析模型(自身,提供方,模型):
        '解析精确模型'
        return 自身.按快照解析模型(自身.当前(),提供方,模型)

    def 按快照解析模型(自身,快照,提供方,模型):
        '在一份已捕获快照上解析精确模型'
        配置项=自身.配置于(快照,提供方)
        已解析模型=自身.模型于(快照,提供方,模型)
        默认档位=可描述思考档位(已解析模型,配置项['reasoning'] if 'reasoning' in 配置项 else None)
        上限表=配置项['configuredMaxTokens']#按模型 id 的上限
        配置上限=上限表[模型] if 模型 in 上限表 else None
        信息={
            'provider':提供方,
            'id':模型,
            'name':已解析模型.name,
            'inputModalities':list(已解析模型.input),
            'context':{'contextWindow':已解析模型.contextWindow},
        }
        if 配置上限 is not None:#配置显式写了按次上限才带 defaultMaxTokens
            信息['defaultMaxTokens']=配置上限
        信息.update(推理信息(已解析模型,默认档位))
        信息.update(对话更新(已解析模型))
        return 信息

    def 准备调用(自身,提供方,模型):
        '把精确模型元数据与最终派发绑到同一代适配器快照'
        快照=自身.当前()
        def 流出(选项):
            '经捕获快照流出'
            return 自身.带快照流出(选项,快照)
        return llm.适配器准备(自身.按快照解析模型(快照,提供方,模型),流出)

    def 流式(自身,选项):
        '流式调用'
        return 自身.带快照流出(选项,自身.当前())

    def 带快照流出(自身,选项,快照):
        '在一份已捕获快照下流式调用'
        停止=选项['stop'] if 'stop' in 选项 else None
        if 停止 is not None:#本后端不支持 GenerateOptions.stop
            raise 大模型错误('llm-pi-ai 不支持停止序列','UNSUPPORTED_OPTION')
        提供方=选项['provider']
        模型标识=选项['model']
        配置项=自身.配置于(快照,提供方)
        模型=自身.模型于(快照,提供方,模型标识)
        更新=对话更新(模型)
        工具=选项.get('tools') or []
        #先看历史里有没有开发者工具变更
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
            请求力度=配置项['reasoning'] if 'reasoning' in 配置项 else None
        推理=解析思考档位(模型,请求力度)
        密钥=自身.配置['resolveApiKey'](提供方,配置项)
        空闲超时毫秒=配置项['streamIdleTimeoutMs']
        看门狗=空闲看门狗(空闲超时毫秒,流空闲超时码)#空闲到点抛超时原因
        #打开上游并消费翻译后的流
        try:
            对话=选项['messages']
            含图片=False
            #先扫一遍对话，决定要不要附件服务
            for 消息 in 对话:
                内容=消息.get('content') or []
                if llm.内容含图片(内容):
                    含图片=True
                    break
            输入=模型.input
            if 含图片 and 'image' not in 输入:
                标识=模型.id
                raise 大模型错误(f'模型 "{标识}" 不接受图片输入','UNSUPPORTED_CONTENT')
            附件=None
            if 含图片:
                解析附件=自身.配置['resolveAttachments'] if 'resolveAttachments' in 自身.配置 else None
                if 解析附件 is not None:
                    附件=解析附件()
            if 含图片 and 附件 is None:
                raise 大模型错误('图片输入需要持久附件服务','UNSUPPORTED_CONTENT')
            def 回放降级(原因):
                '把不可用回放降级通知插件'
                钩子=自身.配置['onReplayDegrade'] if 'onReplayDegrade' in 自身.配置 else None
                if 钩子 is not None:
                    钩子(回放降级细节(提供方,模型标识,原因))
            if 附件 is None:
                上下文=转派上下文(请求,None,回放降级)
            else:
                解析访问=自身.配置['resolveImageAccess'] if 'resolveImageAccess' in 自身.配置 else None
                def 访问引用(引用):
                    '解析一张图的执行世界访问'
                    if 解析访问 is None:
                        return None
                    return 解析访问(附件,引用)
                图片上下文=图片转换上下文(
                    附件,
                    访问引用,
                    配置项['maxRequestImageBytes'],
                    请求图预算(
                        配置项['requestImagePixelBudget'],
                        配置项['requestImageMaxBytes'],
                    ),
                )
                上下文=转派上下文(请求,图片上下文,回放降级)
            流选项=配置流选项(配置项,推理,密钥)
            温度=选项['temperature'] if 'temperature' in 选项 else None
            if 温度 is not None:#请求给了温度才带上；0 是合法温度，不得当缺席
                流选项['temperature']=温度
            上限=选项['maxTokens'] if 'maxTokens' in 选项 else None
            if 上限 is not None:#请求给了上限才带上；0 是合法上限，不得当缺席
                流选项['maxTokens']=上限
            会话=选项['sessionId'] if 'sessionId' in 选项 else None
            if 会话 is not None:
                流选项['sessionId']=str(会话)
            流选项['headers']=请求头(配置项['headers'] if 'headers' in 配置项 else None)
            窗口=模型.contextWindow
            事件=快照.模型集合.streamSimple(模型,上下文,流选项)
            翻译=转流块(事件,窗口,模型标识)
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
            if 取超时(错误,流空闲超时码) is not None or 取超时(看门狗,流空闲超时码) is not None:#空闲超时优先于其它失败
                raise 大模型错误(f'派爱流空闲超过 {空闲超时毫秒} 毫秒','TIMEOUT',{'cause':错误})
            raise 错误
        finally:
            看门狗.释放()
