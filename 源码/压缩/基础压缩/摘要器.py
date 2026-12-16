'默认一次性摘要与耐久检查点装帧'
from dataclasses import dataclass as 数据类
from ...模型后端.llm import (
    内容含图片,
    创建用户消息,
    块组装器,
    语言模型错误,
    需要卸载图片,
    图片卸载必需码,
)
from .异常 import 基础压缩错误
from .配置 import 路由目标

@数据类(frozen=True)
class 摘要产出:
    '一次摘要调用的产出。没有用量时用量是 None'
    摘要:object
    原始输出:object
    语言模型流调用:bool
    提供方:object
    模型:object
    最大令牌:object
    用量:object=None

摘要开标签='<compacted-summary>'#落地检查点节点里包裹结构化摘要的开标签
摘要闭标签='</compacted-summary>'#落地检查点节点里包裹结构化摘要的闭标签

压缩指令='\n'.join([#作为重放对话之后的最后一条用户消息投递
    '你现在担任这个 AI 编程助手的压缩引擎。把上方对话浓缩成结构化检查点，使另一个模型能在不丢失必要上下文的情况下继续工作。',
    '',
    '严格按下面的 Markdown 结构输出：保留每一节，且顺序不变。用简短条目，不要写成散文段落。空节写「（无）」——绝不要删掉某一节。',
    '',
    '## 主要请求与意图',
    '- [用户最初及随后演变的目标；措辞要紧时逐字引用]',
    '',
    '## 关键技术概念',
    '- [正在使用的技术、框架、模式和约定]',
    '',
    '## 文件与代码',
    '- [准确路径：为何重要，关键改动或片段]',
    '',
    '## 错误与修复',
    '- [错误：如何解决，以及相关的用户反馈]',
    '',
    '## 未完成工作',
    '- [已明确要求但尚未完成的工作]',
    '',
    '## 当前工作',
    '- [本检查点时正在进行的具体工作]',
    '',
    '## 下一步',
    '- [紧接最近一次请求的唯一下一步，或「（无）」]',
    '',
    '## 关键上下文',
    '- [决策及其理由、约束、用户偏好、未决问题、继续所需的数据]',
    '',
    '规则：',
    '- 用简洁的中文工程表述。文件路径、命令、错误字符串、标识符、数值、函数签名和语法片段保持原样。',
    '- 如实记录用户反馈和明确指示，尤其是纠正。',
    '- 不要提及这次摘要请求，也不要提及上下文已被压缩。',
    '- 只输出检查点文本：不要调用任何工具，也不要采取其他动作。',
    '- 若对话中已有 '+摘要开标签+' 块，那是先前的检查点。不要逐字照抄：保留仍然成立的事实，丢掉过时的，并把更新的信息合并进同一结构下的一份总摘要。',
])

检查点前言=(#使替换用户消息成为既定上下文，而不是再复述一遍
    '这是自动生成的检查点，浓缩了对话中较早的一段以腾出上下文。'
    '把捕获的上下文当作已确立的背景，在其上继续，不要复述。'
    '从随后的消息直接继续任务，不要提及本检查点。'
)

def 结束错误(结束):
    '结束原因 → 错误；正常完成则无'
    种类=结束['kind']
    if 种类=='error' or 种类=='aborted':
        失败=结束['failure']
        #失败块是流协议。图片卸载要还原成类型，其余码原样带回
        if 失败['code']==图片卸载必需码:
            return 需要卸载图片(失败['message'],失败)
        return 语言模型错误(失败['message'],失败['code'],失败)
    if 种类=='max-tokens':
        return 基础压缩错误('摘要在 token 上限处被截断（检查点不完整）')
    return None

def 摘要文本(块列表):
    '含图片则拒绝，否则只留下 text 块'
    if 内容含图片(块列表):
        raise 语言模型错误('压缩摘要不能含图像输出','UNSUPPORTED_CONTENT')
    文本列表=[]
    for 块 in 块列表:
        if 块['type']=='text':
            文本列表.append(块)
    return 文本列表

def 套上检查点(摘要):
    '返回检查点内容块列表：前言与开标签、摘要块、闭标签'
    return [
        {'type':'text','text':检查点前言+'\n\n'+摘要开标签},
        *摘要,
        {'type':'text','text':摘要闭标签},
    ]

def 经语言模型摘要(上下文,配置,输入,智能体):
    '跑默认的复用缓存 ctx.llm.stream() 摘要调用：重放对话前缀，再把压缩指令追加为最后一条用户消息'
    #路由依次取配置、最近请求、智能体选项，三处都没有就失败
    会话=智能体.session
    请求头=会话.请求头()
    最近头=请求头['config'] if 请求头 is not None and 'config' in 请求头 else None
    if len(配置.摘要提供方 or '')==0:
        摘要路由=None
    else:
        摘要路由=路由目标(配置.摘要提供方,配置.摘要模型)
    选项=智能体.options if 智能体.options is not None else {}
    选项提供方=选项['provider'] if 'provider' in 选项 else None
    选项模型=选项['model'] if 'model' in 选项 else None
    if (选项提供方 is not None and len(选项提供方)>0
            and 选项模型 is not None and len(选项模型)>0):
        智能体目标=路由目标(选项提供方,选项模型)
    else:
        智能体目标=None
    if 最近头 is None:
        最近路由=None
    else:
        最近路由=路由目标(最近头['provider'],最近头['model'])
    目标=摘要路由 if 摘要路由 is not None else (最近路由 if 最近路由 is not None else 智能体目标)
    if 目标 is None:
        raise 基础压缩错误(
            '没有可用于摘要的 provider/model：同时设置 BasicCompactionConfig 的摘要字段，'
            +'或路由过一次请求，或同时设置 AgentOptions 的这两个字段'
        )

    #重放前缀后面追加压缩指令，再按 compaction 用途打开流
    组装器=块组装器()
    消息列表=list(输入.消息)+[创建用户消息({
        'content':[{'type':'text','text':压缩指令}],
        'source':{'kind':'compact-checkpoint'},
    })]
    选项表={
        'provider':目标.提供方,
        'model':目标.模型,
        'messages':消息列表,
        'maxTokens':配置.最大令牌,
        'sessionId':会话.id,
        'purpose':'compaction',
    }
    if 输入.工具 is not None:
        选项表['tools']=list(输入.工具)
    流=上下文.llm.流式(选项表)
    for 块 in 流:
        组装器.推入(块)

    #流结束后只留文本；没有任何非空白就不能当检查点
    错误=结束错误(组装器.结束)
    if 错误 is not None:
        raise 错误
    原始输出=组装器.块列表()
    摘要=摘要文本(原始输出)
    if not any(len((块['text'] if 'text' in 块 else '').strip())>0 for 块 in 摘要):
        raise 基础压缩错误('摘要没有产出任何文本内容')
    return 摘要产出(
        摘要,
        原始输出,
        True,#这次走了 llm.stream
        选项表['provider'],
        选项表['model'],
        配置.最大令牌,
        组装器.用量,
    )
