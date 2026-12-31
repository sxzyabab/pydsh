'默认一次性摘要与耐久检查点装帧'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from dataclasses import dataclass as 数据类
lazy from ...模型后端.llm import (
    内容投影工具,
    消息工具,
    块组装器,
    错误结束,
    中止结束,
    达到令牌上限,
    正常停止,
    工具调用停止,
    语言模型错误,
    需要卸载图片,
    图片卸载必需码,
)
lazy from .异常 import 基础压缩错误
lazy from .配置 import 路由目标
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from .区间 import 摘要输入
    from .配置 import 压缩配置,目标政策
    from ...模型后端.llm import 结束原因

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

近期开标签='<recent-messages>'#检查点闭标签之后引用近期对话的包裹开标签
近期闭标签='</recent-messages>'

@数据类(frozen=True)
class 摘要产出:
    '一次摘要调用的产出。没有用量时用量是 None'
    摘要:tuple
    原始输出:tuple|None
    语言模型流调用:bool
    提供方:str
    模型:str
    最大令牌:int
    用量:object=None

    def 成检查点内容(自身,近期:str|None=None)->list:
        '返回检查点内容块列表：前言与开标签、摘要块、闭标签，闭标签后可选引用块'
        内容=[
            {'type':'text','text':检查点前言+'\n\n'+摘要开标签},
            *[dict(内容块) for 内容块 in 自身.摘要],
            {'type':'text','text':摘要闭标签},
        ]
        if 近期 is not None:
            内容.append({'type':'text','text':近期})
        return 内容

class 近期对话引用:
    '把被遮蔽区间里最新的对话与工具步骤记成文本，塞进检查点'
    用户对话来源=frozenset((
        'user','user-question-reply','im','agent-message','team-message',
        'goal','schedule','webhook',
    ))#只有这些来源算人写的对话
    长文本阈值=2048#单条工具参数或结果超过这么多字符就截中段
    保留头部=1536
    保留尾部=448

    @classmethod
    def 选取(类,消息列表:tuple,预算令牌:int,计量器:object)->str|None:
        '''从最新一条往前收，整条放不下就停。返回包好的引用块，或 None。

        工具结果不单独出现，跟调用它的助手消息一起收。'''
        if 预算令牌<=0:
            return None
        结果表={}
        保留=[]
        已用=0
        下标=len(消息列表)-1
        while 下标>=0:
            消息=消息列表[下标]
            下标-=1
            if 消息['role']=='tool':
                结果表[消息['toolCallId']]=消息
                continue
            条目=类.消息条目(消息,结果表)
            if 消息['role']=='assistant':
                结果表={}#同一调用标识可能在另一步重现
            if len(条目)==0:
                continue
            整条='\n'.join(条目)
            已用+=计量器.计价消息(消息工具.创建用户消息({
                'content':[{'type':'text','text':整条}],
                'source':{'kind':'user'},
            }))
            if 已用>预算令牌:
                break
            保留.append(整条)
        if len(保留)==0:
            return None
        正文='\n\n'.join(reversed(保留))
        return 近期开标签+'\n'+正文+'\n'+近期闭标签

    @classmethod
    def 消息条目(类,消息:dict,结果表:dict)->list:
        '一条消息记成若干行；不是对话就交回空表'
        角色=消息['role']
        if 角色=='user':
            if 消息['source']['kind'] not in 类.用户对话来源:
                return []
            正文=类.内容文本(消息['content'])
            return [] if len(正文)==0 else ['[User] '+正文]
        if 角色!='assistant':
            return []
        条目=[]
        文本段=[块['text'] for 块 in 消息['content'] if 块['type']=='text']
        if len(文本段)>0:
            条目.append('[Assistant] '+'\n'.join(文本段).strip())
        for 块 in 消息['content']:
            if 块['type']!='tool-call':
                continue
            结果=结果表.get(块['id'])
            if 结果 is not None and 结果['isError']:
                continue#失败的调用不引用
            条目.append('[Tool call] '+块['name']+'('+类.截中段(块['arguments'])+')')
            if 结果 is not None:
                条目.append('[Tool result] '+类.截中段(类.内容文本(结果['content'])))
        return 条目

    @classmethod
    def 内容文本(类,内容块列表:list)->str:
        '只取文本块；图片与文件只留一个占位名'
        段=[]
        for 块 in 内容块列表:
            种类=块['type']
            if 种类=='text':
                段.append(块['text'])
            elif 种类=='image':
                名称=块['attachment'].get('name')
                段.append('[image]' if 名称 is None else '[image: '+名称+']')
            elif 种类=='file':
                段.append('[file]')
        return '\n'.join(段).strip()

    @classmethod
    def 截中段(类,文本:str)->str:
        '超过阈值就把中段换成省略说明'
        if len(文本)<=类.长文本阈值:
            return 文本
        省略=len(文本)-类.保留头部-类.保留尾部
        return (文本[:类.保留头部]
            +'\n[... '+str(省略)+' characters omitted ...]\n'
            +文本[len(文本)-类.保留尾部:])

class 摘要工具:
    '默认摘要流程的结束原因转换、文本筛选与调用'
    @staticmethod
    def 结束错误(结束:结束原因)->基础压缩错误|语言模型错误|None:
        '结束原因 → 错误；正常完成则无'
        match 结束:
            case 错误结束() | 中止结束():
                失败=结束.转字典()
                #失败块是流协议。图片卸载要还原成类型，其余码原样带回
                if 结束.失败码==图片卸载必需码:
                    return 需要卸载图片(结束.失败消息,失败)
                return 语言模型错误(结束.失败消息,结束.失败码,失败)
            case 达到令牌上限():
                return 基础压缩错误('摘要在 token 上限处被截断（检查点不完整）')
            case 正常停止() | 工具调用停止():
                return None
            case _:
                raise 基础压缩错误('摘要结束原因无法识别：'+type(结束).__name__)

    @staticmethod
    def 摘要文本(内容块列表:list)->tuple:
        '含图片则拒绝，否则只留下 text 块'
        if 内容投影工具.内容含图片(内容块列表):
            raise 语言模型错误('压缩摘要不能含图像输出','UNSUPPORTED_CONTENT')
        文本块列表=[]
        for 内容块 in 内容块列表:
            if 内容块['type']=='text':
                文本块列表.append(内容块)
        return tuple(文本块列表)

    @staticmethod
    def 经语言模型摘要(上下文:上下文,配置:压缩配置|目标政策,输入:摘要输入,智能体:object)->摘要产出:
        '跑默认的复用缓存 ctx.llm.stream() 摘要调用：重放对话前缀，再把压缩指令追加为最后一条用户消息'
        #路由依次取配置、最近请求、智能体选项，三处都没有就失败
        会话=智能体.session
        请求头=会话.请求头()
        最近配置=请求头['config'] if 请求头 is not None and 'config' in 请求头 else None
        最近路由=路由目标.从配置(最近配置)
        if len(配置.摘要提供方 or '')==0:
            摘要路由=None
        else:
            摘要路由=路由目标(配置.摘要提供方,配置.摘要模型)
        选项=智能体.options if 智能体.options is not None else {}
        智能体目标=路由目标.从配置(选项)
        目标=摘要路由 if 摘要路由 is not None else (最近路由 if 最近路由 is not None else 智能体目标)
        if 目标 is None:
            raise 基础压缩错误(
                '没有可用于摘要的 provider/model：同时设置 BasicCompactionConfig 的摘要字段，'
                +'或路由过一次请求，或同时设置 AgentOptions 的这两个字段'
            )
        #重放前缀后面追加压缩指令，再按 compaction 用途打开流
        组装器=块组装器()
        消息列表=[*输入.消息,消息工具.创建用户消息({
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
        输出流=上下文.llm.流式(选项表)
        for 流块 in 输出流:
            组装器 << 流块
        #流结束后只留文本；没有任何非空白就不能当检查点
        错误=摘要工具.结束错误(组装器.结束)
        if 错误 is not None:
            raise 错误
        原始输出=组装器.块列表()
        摘要=摘要工具.摘要文本(原始输出)
        if not any(len((内容块['text'] if 'text' in 内容块 else '').strip())>0 for 内容块 in 摘要):
            raise 基础压缩错误('摘要没有产出任何文本内容')
        return 摘要产出(
            摘要,
            tuple(原始输出),
            True,#这次走了 llm.stream
            目标.提供方,
            目标.模型,
            配置.最大令牌,
            组装器.用量,
        )
