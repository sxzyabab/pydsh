'回放适配器与安装：把脚本按会话推进，产出流或抛出既定错误'
from __future__ import annotations
lazy import threading,time
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ...模型后端.llm import 语言模型适配器,重试政策工具,语言模型错误
lazy from ...模型后端.llm import 附件引用工具
lazy from ...模型后端.llm import 标识构造工具
lazy from ...附件.附件 import 投影尺寸#句柄文案要的宽高是数据类，不是字典
lazy from .异常 import 回放错误
lazy from .回放脚本 import 回放脚本工具
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...模型后端.llm import 普通重试政策,始终重试政策

__all__=[
    '回放适配器','回放句柄','回放安装器','回放播放器',
]

徽章语气=frozenset(['neutral','info','success','warning'])#选择器徽章允许的语气
匿名会话键='\0anon\0'#不带 sessionId 的调用共用一个绑定

class 回放适配器(语言模型适配器):
    '使已配置提供方目录可发现、且无提供方 I/O 的回放适配器'

    def __init__(自身,提供方列表:list,回放:可调用):
        '记下提供方映射与回放实现'
        super().__init__()
        自身.提供方表={项['id']:项 for 项 in 提供方列表}
        自身.回放=回放

    def 提供方简介(自身,提供方:str)->dict:
        '咨询信息'
        配置=自身.提供方表.get(提供方)
        if 配置 is None:
            return super().提供方简介(提供方)
        return {'id':提供方,'name':配置.get('name') or 提供方}

    def 提供方重试政策(自身,提供方:str)->普通重试政策|始终重试政策|None:
        '可选提供方重试政策'
        配置=自身.提供方表.get(提供方)
        if 配置 is None:
            return super().提供方重试政策(提供方)
        if 'retryPolicy' not in 配置:
            return None
        return 重试政策工具.解析重试政策(配置['retryPolicy'],f'llm-replay: provider "{提供方}" retryPolicy')

    def 图片请求定价(自身,提供方:str,模型:str)->dict|None:
        '可选平坦视觉 token 价'
        配置=自身.提供方表.get(提供方)
        模型列表=配置.get('models') if 配置 else None
        命中=next((候 for 候 in (模型列表 or []) if 候.get('id')==模型),None)
        视觉=None if 命中 is None else 命中.get('imageRequestTokens')
        if 视觉 is None:
            return None
        def 计价(图像列表:list)->list:
            '按出现计价；卸载图视觉 token 为 0'
            结果=[]
            for 项 in 图像列表:#逐项，每项都是附件加卸载标记
                引用=项['attachment']
                if 项.get('offloaded') is True:
                    结果.append({'visualTokens':0,'text':附件引用工具.卸载图片文案(引用)})
                else:
                    结果.append({
                        'visualTokens':视觉,
                        'text':附件引用工具.请求图片句柄文案(引用,投影尺寸(引用['width'],引用['height'])),
                    })
            return 结果
        return {'priceImages':计价}

    def 列出模型(自身,提供方:str)->list:
        '列出咨询模型'
        配置=自身.提供方表.get(提供方)
        if 配置 is None:
            return []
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

    def 解析模型(自身,提供方:str,模型:str)->dict:
        '解析模型元数据'
        配置=自身.提供方表.get(提供方)
        if 配置 is None:
            return {'provider':提供方,'id':模型,'name':模型}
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
                推理={'efforts':[{'id':标识构造工具.推理力度标识(标识),'name':标识} for 标识 in 命中['reasoningEfforts']]}
                if 命中.get('defaultReasoningEffort') is not None:
                    推理['defaultEffort']=标识构造工具.推理力度标识(命中['defaultReasoningEffort'])
                结果['reasoning']=推理
        return 结果

    def 流式(自身,选项:dict)->object:
        '委托回放实现'
        return 自身.回放(选项)

class 回放播放器:
    '按节拍把一条已解析回放条目变成模型分片'

    def __init__(自身,节拍毫秒:int):
        '记下每片之间的等待毫秒'
        自身.节拍毫秒=节拍毫秒

    def 节拍延迟(自身):
        '按配置等待；零节拍就是连续吐出'
        if 自身.节拍毫秒<=0:
            return
        time.sleep(自身.节拍毫秒/1000)

    def 播放(自身,条目:dict):
        '回吐已记录流；抛错与挂起按条目种类收尾'
        种类=条目['kind']
        if 种类=='chunks':
            for 分片 in 条目['chunks']:
                自身.节拍延迟()
                yield 分片
            return
        if 种类=='throw':
            for 分片 in 条目['chunks']:
                自身.节拍延迟()
                yield 分片
            raise 语言模型错误(条目['message'],条目['code'])
        if 种类!='hang':
            raise 回放错误('回放条目种类不认识：'+repr(种类))
        yield {'type':'block-start','index':0,'blockType':'text'}
        yield {'type':'text-delta','index':0,'text':'partial'}
        if 条目.get('readyFile') is not None:
            with open(条目['readyFile'],'w',encoding='utf-8') as 句柄:
                句柄.write('')
        threading.Event().wait()#挂起记录一直等到调用方放弃这次流

    @staticmethod
    def 提供方已接受(条目:dict)->bool:
        '脚本化提供方调用是否到达在线适配器的 2xx 后提交点'
        种类=条目['kind']
        if 种类=='chunks' or 种类=='hang':
            return True
        if 种类=='throw':
            return 条目['accepted'] if 'accepted' in 条目 else len(条目['chunks'])>0
        raise 回放错误('回放接受判定种类不认识：'+repr(种类))

class 会话游标:
    '一个实时会话在它认领的脚本里走到的位置'

    def __init__(自身,条目列表:list|tuple):
        '从脚本开头开始'
        自身.条目列表=条目列表
        自身.已消费数=0

class 回放绑定表:
    '实时会话到已录制脚本的认领与消费进度'

    def __init__(自身,脚本列表:list):
        '脚本按绑定顺序排好，主脚本先被认领'
        自身.脚本列表=脚本列表
        自身.游标表={}
        自身.实时会话标识列表=[None]*len(脚本列表)
        自身.下一脚本=0

    def 认领(自身,键:str)->会话游标|None:
        '给新出现的会话认领下一份脚本；脚本用尽时返回 None'
        if 自身.下一脚本>=len(自身.脚本列表):
            return None
        脚本索引=自身.下一脚本
        自身.下一脚本+=1
        游标=会话游标(自身.脚本列表[脚本索引]['entries'])
        自身.游标表[键]=游标
        if 键!=匿名会话键:
            自身.实时会话标识列表[脚本索引]=键
        return 游标

    def 取下一次(自身,游标:会话游标)->tuple:
        '前进一格，交出这一格的序号与条目；越界时条目为 None'
        索引=游标.已消费数
        游标.已消费数+=1
        条目=游标.条目列表[索引] if 索引<len(游标.条目列表) else None
        return 索引,条目

    def 未消费问题(自身)->list:
        '列出没绑定到实时会话或没消费完的脚本'
        问题=[]
        if 自身.下一脚本<len(自身.脚本列表):
            问题.append(
                f'{len(自身.脚本列表)-自身.下一脚本} recorded script(s) never bound to a live session',
            )
        for 键,游标 in 自身.游标表.items():
            if 游标.已消费数<len(游标.条目列表):
                谁='the anonymous session' if 键==匿名会话键 else f'session {键}'
                问题.append(f'{谁} 消费了 {游标.已消费数}/{len(游标.条目列表)} 次已记录调用')
        return 问题

class 回放句柄:
    '安装结果的拆除入口与收尾消费检查。持回调，保持普通类'

    def __init__(自身,拆除:可调用,绑定表:回放绑定表):
        '记下拆除回调与绑定表'
        自身.拆除=拆除
        自身.绑定表=绑定表

    def 释放(自身):
        '移除本次安装登记的适配器或监听'
        自身.拆除()

    def 断言已消费(自身):
        '每个录制脚本都绑定到实时会话并消费完，否则抛出'
        问题=自身.绑定表.未消费问题()
        if len(问题)>0:
            raise 回放错误(
                f"llm-replay：夹具没有用完 — {'; '.join(问题)}；场景发起的模型调用少于记录",
            )

class 回放安装器:
    '把已录制脚本装成每会话位置的模型回放，节奏在构造时校验一次'

    def __init__(自身,上下文:上下文,配置:dict):
        '校验节奏，再记下回放所需的上下文、播放器与绑定表'
        节拍=配置.get('paceMs') or 0
        if not isinstance(节拍,int) or isinstance(节拍,bool) or 节拍<0:
            raise 回放错误(f"llm-replay：paceMs 必须是非负整数，实际是 {配置.get('paceMs')!r}")
        自身.上下文=上下文
        自身.配置=配置
        自身.播放器=回放播放器(节拍)
        自身.绑定表=回放绑定表(回放脚本工具.加载会话脚本(配置))

    def 安装(自身)->回放句柄:
        '有提供方目录就注册适配器，否则挂 llm/stream 监听'
        提供方列表=自身.配置.get('providers') or []
        if len(提供方列表)>0:
            拆除=自身.上下文.llm.注册适配器(
                [项['id'] for 项 in 提供方列表],回放适配器(提供方列表,自身.回放条目流),
            )
        else:
            拆除=自身.上下文.监听('llm/stream',自身.回放流监听)
        return 回放句柄(拆除,自身.绑定表)

    def 回放流监听(自身,派发对象:object,选项:dict,下一:可调用)->object:
        '用回放脚本代替下游流'
        return 自身.回放条目流(选项)

    def 回放条目流(自身,选项:dict)->object:
        '按会话推进游标，产出这一格条目的流'
        绑定表=自身.绑定表
        键=选项.get('sessionId') or 匿名会话键
        游标=绑定表.游标表.get(键)
        未记录=False
        if 游标 is None:
            游标=绑定表.认领(键)
            if 游标 is None:#实时会话比录制时多，多出来的会话没有脚本
                未记录=True
                游标=会话游标(())
        已见=绑定表.下一脚本
        总数=len(绑定表.脚本列表)
        索引,条目=绑定表.取下一次(游标)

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
                    +f'但其脚本只有 {len(游标.条目列表)} 条；请重新录制该场景',
                )
            已解析=回放脚本工具.解析脚本条目(
                回放脚本工具.物化会话令牌(条目,绑定表.实时会话标识列表),选项.get('messages'),
            )
            if 选项.get('provider')=='deepseek-official' and 回放播放器.提供方已接受(已解析):
                扩展=自身.上下文.获取服务('deepseekLlmApiExtensions')
                if 扩展 is not None:
                    请求={'body':{'messages':[]},'signal':选项.get('signal')}
                    if 选项.get('sessionId') is not None:
                        请求['sessionId']=str(选项['sessionId'])
                    if 选项.get('purpose') is not None:
                        请求['purpose']=选项['purpose']
                    扩展.准备(请求).接纳()
            yield from 自身.播放器.播放(已解析)
        return 生成()

    @staticmethod
    def 安装LLM回放(上下文:上下文,配置:dict)->回放句柄:
        '安装每会话位置回放。配置是插件配置字典，节奏在这里校验一次'
        return 回放安装器(上下文,配置).安装()

    @staticmethod
    def 校验已配置模型(提供方列表:list|None):
        '校验 inputModalities 与 imageRequestTokens'
        for 提供方 in 提供方列表 or []:
            for 模型 in 提供方.get('models') or []:

                #模态只许 text 和 image。图像价要是正整数，并且模态里有 image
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
                        +'必须是正整数',
                    )
                if 图像价 is not None and (模态 is None or 'image' not in 模态):
                    raise 回放错误(
                        f'llm-replay: provider "{提供方["id"]}" model "{模型["id"]}" imageRequestTokens '
                        +'要求 inputModalities 包含 "image"',
                    )

                #系统提示词和工具声明的更新策略只收约定的那几种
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

                #徽章要有能显示的文本，语气只能是那四种
                if 模型.get('badge') is not None and not 回放安装器.徽章可显示(模型['badge']):
                    raise 回放错误(
                        f'llm-replay：提供方 "{提供方["id"]}" 模型 "{模型["id"]}" 的 badge 需要非空白文本或译文，'
                        +'译文须有 "en" 项，语气须为 neutral、info、success 或 warning',
                    )

    @staticmethod
    def 徽章可显示(值:object)->bool:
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

