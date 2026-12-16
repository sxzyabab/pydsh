'回放适配器与安装：把脚本按会话推进，产出流或抛出既定错误'
import os,threading,time
from ...模型后端.llm import 语言模型适配器,解析重试政策,语言模型错误
from ...模型后端.llm import 请求图片句柄文案,卸载图片文案
from ...模型后端.llm import 推理力度标识
from ...附件.附件 import 投影尺寸#句柄文案要的宽高是数据类，不是字典
from .异常 import 回放错误
from .回放脚本 import 加载会话脚本,解析脚本条目,物化会话令牌

__all__=[
    '回放适配器','安装LLM回放','校验已配置模型','徽章可显示',
]

徽章语气=frozenset(['neutral','info','success','warning'])#选择器徽章允许的语气

class 回放适配器(语言模型适配器):
    '使已配置提供方目录可发现、且无提供方 I/O 的回放适配器'

    def __init__(自身,提供方列表,回放):
        '记下提供方映射与回放实现'
        super().__init__()
        自身._providers={项['id']:项 for 项 in 提供方列表}
        自身._replay=回放

    def providerInfo(自身,提供方):
        '咨询信息'
        if 提供方 not in 自身._providers:
            return super().providerInfo(提供方)
        配置=自身._providers[提供方]
        return {'id':提供方,'name':配置.get('name') or 提供方}

    def providerRetryPolicy(自身,提供方):
        '可选提供方重试政策'
        if 提供方 not in 自身._providers:
            return super().providerRetryPolicy(提供方)
        配置=自身._providers[提供方]
        if 'retryPolicy' not in 配置:
            return None
        政策=配置['retryPolicy']
        return 解析重试政策(政策,f'llm-replay: provider "{提供方}" retryPolicy')

    def imageRequestPricing(自身,提供方,模型):
        '可选平坦视觉 token 价'
        配置=自身._providers.get(提供方)
        模型列表=配置.get('models') if 配置 else None
        命中=next((候 for 候 in (模型列表 or []) if 候.get('id')==模型),None)
        视觉=None if 命中 is None else 命中.get('imageRequestTokens')
        if 视觉 is None:
            return None
        def 计价(图像列表):
            '按出现计价；卸载图视觉 token 为 0'
            结果=[]
            for 项 in 图像列表:#逐项，每项都是附件加卸载标记
                引用=项['attachment']
                if 项.get('offloaded') is True:
                    结果.append({'visualTokens':0,'text':卸载图片文案(引用)})
                else:
                    结果.append({'visualTokens':视觉,'text':请求图片句柄文案(引用,投影尺寸(引用['width'],引用['height']))})
            return 结果
        return {'priceImages':计价}

    def listModels(自身,提供方):
        '列出咨询模型'
        if 提供方 not in 自身._providers:
            return []
        配置=自身._providers[提供方]
        结果=[]
        for 模型 in 配置.get('models') or []:
            项={'provider':提供方,'id':模型['id'],'name':模型.get('name') or 模型['id']}
            if 模型.get('description') is not None:
                项['description']=模型['description']
            if 模型.get('inputModalities') is not None:
                项['inputModalities']=list(模型['inputModalities'])
            if 模型.get('badge') is not None:
                项['badge']=模型['badge']#原样交给目录
            结果.append(项)
        return 结果

    def resolveModel(自身,提供方,模型):
        '解析模型元数据'
        if 提供方 not in 自身._providers:
            return {'provider':提供方,'id':模型,'name':模型}
        配置=自身._providers[提供方]
        命中=next((候 for 候 in (配置.get('models') or []) if 候.get('id')==模型),None)
        结果={'provider':提供方,'id':模型,'name':(命中.get('name') if 命中 else None) or 模型}
        if 命中 is not None:
            if 命中.get('description') is not None:
                结果['description']=命中['description']
            if 命中.get('inputModalities') is not None:
                结果['inputModalities']=list(命中['inputModalities'])
            if 命中.get('contextWindow') is not None:
                结果['context']={'contextWindow':命中['contextWindow']}
            if 命中.get('defaultMaxTokens') is not None:
                结果['defaultMaxTokens']=命中['defaultMaxTokens']
            if 命中.get('systemPromptUpdate') is not None:
                结果['systemPromptUpdate']=命中['systemPromptUpdate']
            if 命中.get('toolUpdate') is not None:
                结果['toolUpdate']=命中['toolUpdate']
            if 命中.get('reasoningEfforts') is not None:
                推理={'efforts':[{'id':推理力度标识(标识),'name':标识} for 标识 in 命中['reasoningEfforts']]}
                if 命中.get('defaultReasoningEffort') is not None:
                    推理['defaultEffort']=推理力度标识(命中['defaultReasoningEffort'])
                结果['reasoning']=推理
        return 结果

    def stream(自身,选项):
        '委托回放实现'
        return 自身._replay(选项)

def 节拍延迟(毫秒,信号):
    '等待毫秒'
    if 毫秒<=0:
        return
    time.sleep(毫秒/1000)

def 回放条目流(条目,信号,节拍毫秒):
    '回吐已记录流'
    种类=条目['kind']
    if 种类=='chunks':
        for 分片 in 条目['chunks']:
            节拍延迟(节拍毫秒,信号)
            yield 分片
        return
    if 种类=='throw':
        for 分片 in 条目['chunks']:
            节拍延迟(节拍毫秒,信号)
            yield 分片
        raise 语言模型错误(条目['message'],条目['code'])
    if 种类=='hang':
        yield {'type':'block-start','index':0,'blockType':'text'}
        yield {'type':'text-delta','index':0,'text':'partial'}
        if 条目.get('readyFile') is not None:
            with open(条目['readyFile'],'w',encoding='utf-8') as 句柄:
                句柄.write('')
        threading.Event().wait()#这条记录本身不返回
    raise ValueError('回放条目种类不认识：'+repr(条目))

def 提供方已接受(条目):
    '脚本化提供方调用是否到达在线适配器的 2xx 后提交点'
    种类=条目['kind']
    if 种类 in ('chunks','hang'):
        return True
    if 种类=='throw':
        return 条目['accepted'] if 'accepted' in 条目 else len(条目['chunks'])>0#accepted 或有前缀
    raise ValueError('回放接受判定种类不认识：'+repr(条目))

def 安装LLM回放(上下文,配置):
    '安装每会话位置回放'
    节拍=配置.get('paceMs') or 0
    if not isinstance(节拍,int) or isinstance(节拍,bool) or 节拍<0:
        raise 回放错误(f"llm-replay：paceMs 必须是非负整数，实际是 {配置.get('paceMs')!r}")
    脚本列表=加载会话脚本(配置)
    绑定={}
    实时会话标识列表=[None]*len(脚本列表)
    下一脚本=[0]
    匿名='\0anon\0'
    def 回放(选项):
        '按会话推进游标并产出流'
        键=选项.get('sessionId') or 匿名
        状态=绑定.get(键)
        未记录=False
        if 状态 is None:
            if 下一脚本[0]>=len(脚本列表):
                未记录=True
                状态={'entries':[],'cursor':0}
            else:
                脚本索引=下一脚本[0]
                下一脚本[0]+=1
                状态={'entries':脚本列表[脚本索引]['entries'],'cursor':0}
                绑定[键]=状态
                if 键!=匿名:
                    实时会话标识列表[脚本索引]=键
        已见=下一脚本[0]
        总数=len(脚本列表)
        索引=状态['cursor']
        状态['cursor']=索引+1
        条目=状态['entries'][索引] if 索引<len(状态['entries']) else None
        def 生成():
            '产出回放分片'
            if 未记录:
                raise 回放错误(
                    f'llm-replay：收到来自未记录会话的模型调用（#{已见+1}）；'
                    +f'该场景只记录了 {总数} 个会话 — 请重新录制',
                )
            if 条目 is None:
                raise 回放错误(
                    f'llm-replay：脚本已用尽 — 会话请求了第 #{索引+1} 次模型调用，'
                    +f"但其脚本只有 {len(状态['entries'])} 条；请重新录制该场景",
                )
            已解析=解析脚本条目(物化会话令牌(条目,实时会话标识列表),选项.get('messages'))
            if 选项.get('provider')=='deepseek-official' and 提供方已接受(已解析):
                扩展=上下文.获取服务('deepseekLlmApiExtensions')
                if 扩展 is not None:
                    信号=选项.get('signal')
                    准备=扩展.prepare({
                        'body':{'messages':[]},
                        'signal':信号,
                        **({'sessionId':str(选项['sessionId'])} if 选项.get('sessionId') is not None else {}),
                        **({'purpose':选项['purpose']} if 选项.get('purpose') is not None else {}),
                    })
                    准备.accept()
            yield from 回放条目流(已解析,选项.get('signal'),节拍)
        return 生成()
    提供方列表=配置.get('providers') or []
    if len(提供方列表)>0:
        拆除=上下文.llm.registerAdapter([项['id'] for 项 in 提供方列表],回放适配器(提供方列表,回放))
    else:
        def 回放流(派发对象,选项,下一):
            '用回放脚本代替下游流'
            return 回放(选项)
        拆除=上下文.监听('llm/stream',回放流)
    def 断言已消费():
        '拆除时消费检查'
        问题=[]
        if 下一脚本[0]<len(脚本列表):
            问题.append(f'{len(脚本列表)-下一脚本[0]} recorded script(s) never bound to a live session')
        for 键,状态 in 绑定.items():
            if 状态['cursor']<len(状态['entries']):
                谁='the anonymous session' if 键==匿名 else f'session {键}'
                问题.append(f"{谁} 消费了 {状态['cursor']}/{len(状态['entries'])} 次已记录调用")
        if 问题:
            raise 回放错误(f"llm-replay：夹具没有用完 — {'; '.join(问题)}；场景发起的模型调用少于记录")
    return {'dispose':拆除,'assertConsumed':断言已消费}

def 徽章可显示(值):
    '非空白字面量，或带 en 的译文，并且语气在四种之内'
    if not isinstance(值,dict):
        return False
    文本=值.get('text')
    if isinstance(文本,dict):
        诸文=list(文本.values())
        文本形态='en' in 文本
    else:
        诸文=[文本]
        文本形态=isinstance(文本,str)
    return 值.get('tone') in 徽章语气 and 文本形态 and all(isinstance(项,str) and 项.strip()!='' for 项 in 诸文)

def 校验已配置模型(提供方列表):
    '校验 inputModalities 与 imageRequestTokens'
    for 提供方 in 提供方列表 or []:
        for 模型 in 提供方.get('models') or []:

            # 模态只许 text 和 image。图像价要是正整数，并且模态里有 image
            模态=模型.get('inputModalities')
            if 模态 is not None and (not isinstance(模态,list) or not all(项 in ('text','image') for 项 in 模态)):
                raise 回放错误(
                    f'llm-replay: provider "{提供方["id"]}" model "{模型["id"]}" inputModalities '
                    +'必须是只含 "text" 和 "image" 的数组',
                )
            图像价=模型.get('imageRequestTokens')
            if 图像价 is not None and (not isinstance(图像价,int) or isinstance(图像价,bool) or 图像价<=0):
                raise 回放错误(
                    f'llm-replay: provider "{提供方["id"]}" model "{模型["id"]}" imageRequestTokens '
                    +'必须是正安全整数',
                )
            if 图像价 is not None and (模态 is None or 'image' not in 模态):
                raise 回放错误(
                    f'llm-replay: provider "{提供方["id"]}" model "{模型["id"]}" imageRequestTokens '
                    +'要求 inputModalities 包含 "image"',
                )

            # 系统提示词和工具声明的更新策略只收约定的那几种
            系统提示更新=模型.get('systemPromptUpdate')
            if 系统提示更新 is not None and 系统提示更新!='in-history':
                raise 回放错误(
                    f'llm-replay: provider "{提供方["id"]}" model "{模型["id"]}" systemPromptUpdate '
                    +'若给出则必须是 "in-history"',
                )
            工具更新=模型.get('toolUpdate')
            if 工具更新 is not None and 工具更新 not in ('in-history','addition-only'):
                raise 回放错误(
                    f'llm-replay: provider "{提供方["id"]}" model "{模型["id"]}" toolUpdate '
                    +'若给出则必须是 "in-history" 或 "addition-only"',
                )

            # 徽章要有能显示的文本，语气只能是那四种
            if 模型.get('badge') is not None and not 徽章可显示(模型['badge']):
                raise 回放错误(
                    f'llm-replay：提供方 "{提供方["id"]}" 模型 "{模型["id"]}" 的 badge 需要非空白文本或译文，'
                    +'译文须有 "en" 项，语气须为 neutral、info、success 或 warning',
                )
