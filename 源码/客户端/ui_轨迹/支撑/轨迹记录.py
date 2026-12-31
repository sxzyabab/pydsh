'账本值对象：时长标签、源块、用量、助手块、格、记录、组、轮次、请求与请求行'
from __future__ import annotations
lazy import json
lazy from dataclasses import dataclass as 数据类,replace as 替换字段
lazy from datetime import datetime
lazy from ....基础设施.通用工具 import 是否有限数
lazy from ....工具.值 import 解析数据类,字段,任意json

__all__=[
    '运行态','轨迹键工具','轨迹时长工具','时长格式','源块','轨迹用量','助手指标',
    '结果摘要','概述行','内容块列','助手块','文本块','思考块','图片块','工具调用块',
    '其他块','请求记录','请求行','账本格','账本记录','账本组','账本轮次',
    '账本种类名','账本种类类',
]

账本种类名=frozendict({
    'system':'系统','user':'用户','context':'上下文','compacted':'已压缩',
    'message':'助手','tool':'工具','subtool':'子工具',
})
账本种类类=frozendict({
    'system':'systemNeutral','user':'user','context':'contextGreen','compacted':'compacted',
    'message':'assistantVioletBright','tool':'toolAmber','subtool':'subtoolAmber',
})


class 运行态:
    '一格或一次请求的运行态。线上值只在账本里流动，界面一律用中文'
    错误='error'
    等待='running'
    完成='complete'

    @staticmethod
    def 文本(状态:str)->str:
        '运行态的中文'
        if 状态==运行态.错误:
            return '失败'
        if 状态==运行态.等待:
            return '等待中'
        return '已完成'


class 轨迹键工具:
    '账本里的合成键：请求组键与步键'
    @staticmethod
    def 请求键(回合:object,组名:object)->str:
        '轮次和组名合成账本里的组键'
        return str(回合)+'\u0000'+str(组名)

    @staticmethod
    def 步键(回合:object,步号:object)->str:
        'NUL 分隔回合与步'
        return str(回合)+'\u0000'+str(步号)


class 轨迹时长工具:
    '纪元毫秒的取舍与差值，以及本地时刻标签'
    @staticmethod
    def 有限时间(时间:object)->object|None:
        '可用作绝对时间的纪元毫秒，否则 None'
        if 是否有限数(时间) is not True:
            return None
        return 时间

    @staticmethod
    def 秒差(较晚:object,较早:object)->float|None:
        '两个纪元毫秒之差得到自身秒数；任一不可用则为 None'
        if 较早 is None or 是否有限数(较晚) is not True or 是否有限数(较早) is not True:
            return None
        return max(0,(较晚-较早)/1000)

    @staticmethod
    def 记录时刻(时间戳:object)->str:
        '把毫秒时间戳格式成本地时刻'
        时刻=datetime.fromtimestamp(时间戳/1000)
        return 时刻.strftime('%H:%M:%S')+'.'+str(时刻.microsecond//1000).zfill(3)


class 时长格式:
    '轨迹里的时长标签。未知时长一律是破折号'
    @staticmethod
    def 毫秒(毫秒:object)->str:
        '千分位分隔的整毫秒标签'
        if 是否有限数(毫秒) is not True:
            return '—'
        整数=str(round(毫秒))
        符号=''
        数字=整数
        if 整数.startswith('-'):
            符号='-'
            数字=整数[1:]
        分组=[]
        while len(数字)>3:
            分组.append(数字[-3:])
            数字=数字[:-3]
        分组.append(数字)
        分组.reverse()
        return 符号+','.join(分组)+' 毫秒'

    @staticmethod
    def 秒(秒:object)->str:
        '以秒给出的经过时长，按毫秒标签写'
        if 秒 is None:
            return 时长格式.毫秒(None)
        return 时长格式.毫秒(秒*1000)

    @staticmethod
    def 紧凑(毫秒:object)->str:
        '不足一秒用毫秒，否则用秒'
        if 毫秒<1000:
            return str(round(毫秒))+' 毫秒'
        小数=2 if 毫秒<10000 else 1
        return format(毫秒/1000,'.'+str(小数)+'f')+' 秒'


@解析数据类(错误=ValueError)
class 源块:
    '源顺序里的一块原始内容。附件只留在图片与文件块上'
    种类:str=字段()
    内容:str=字段()
    图片附件:任意json|None=字段(默认值=None)
    文件附件:任意json|None=字段(默认值=None)
    调用标识:str|None=字段(默认值=None)
    工具名:str|None=字段(默认值=None)

    @classmethod
    def 从原始(类,值:object)->源块:
        '把内容块或任意值收成源块。认不出的块按 JSON 记，多余键不读'
        if not isinstance(值,dict):
            return 类(种类='unknown',内容=类.序列化(值))
        类型=值['type'] if isinstance(值.get('type'),str) else 'unknown'
        调用标识=值['callId'] if isinstance(值.get('callId'),str) else None
        工具名=值['toolName'] if isinstance(值.get('toolName'),str) else None
        if isinstance(值.get('text'),str):
            种类='thinking' if 类型=='reasoning' else 类型
            return 类(种类=种类,内容=值['text'],调用标识=调用标识,工具名=工具名)
        附件=值.get('attachment')
        有附件=isinstance(附件,dict) and isinstance(附件.get('attachmentId'),str)
        if 类型=='image' and 有附件:
            return 类(种类=类型,内容=类.序列化(值),图片附件=附件,调用标识=调用标识,工具名=工具名)
        if 类型=='file' and 有附件:
            return 类(种类=类型,内容=类.序列化(值),文件附件=附件,调用标识=调用标识,工具名=工具名)
        return 类(种类=类型,内容=类.序列化(值),调用标识=调用标识,工具名=工具名)

    @staticmethod
    def 序列化(值:object)->str:
        '缩进 JSON；空串退回 str'
        文本=json.dumps(值,indent=2,ensure_ascii=False)
        if 文本:
            return 文本
        return str(值)


@解析数据类(错误=ValueError)
class 轨迹用量:
    '一条请求或一格消息的令牌用量。缺席的项留 None'
    输入:int|None=字段(键名='inputTokens',默认值=None)
    缓存读:int|None=字段(键名='cacheReadTokens',默认值=None)
    缓存写:int|None=字段(键名='cacheWriteTokens',默认值=None)
    输出:int|None=字段(键名='outputTokens',默认值=None)
    推理:int|None=字段(键名='reasoningTokens',默认值=None)

    @classmethod
    def 从提供方(类,值:object)->轨迹用量|None:
        '把提供方用量收成轨迹用量。五项全无时是 None，多余键不读'
        if not isinstance(值,dict):
            return None
        用量=类.解析({
            'inputTokens':值.get('inputTokens'),
            'cacheReadTokens':值.get('cacheReadTokens'),
            'cacheWriteTokens':值.get('cacheWriteTokens'),
            'outputTokens':值.get('outputTokens'),
            'reasoningTokens':值.get('reasoningTokens'),
        })
        if 用量.全缺():
            return None
        return 用量

    def 全缺(自身)->bool:
        '五项都没给'
        return (
            自身.输入 is None and 自身.缓存读 is None and 自身.缓存写 is None
            and 自身.输出 is None and 自身.推理 is None
        )

    def 累加(自身,下一:轨迹用量|None)->轨迹用量:
        '把下一份用量加进来。两边都缺的项留空'
        if 下一 is None:
            return 自身
        return 轨迹用量(
            输入=轨迹用量.相加(自身.输入,下一.输入),
            缓存读=轨迹用量.相加(自身.缓存读,下一.缓存读),
            缓存写=轨迹用量.相加(自身.缓存写,下一.缓存写),
            输出=轨迹用量.相加(自身.输出,下一.输出),
            推理=轨迹用量.相加(自身.推理,下一.推理),
        )

    @staticmethod
    def 相加(左:int|None,右:int|None)->int|None:
        '两项都缺时仍缺，否则按零补齐再相加'
        if 左 is None and 右 is None:
            return None
        return (左 or 0)+(右 or 0)


@数据类(frozen=True)
class 助手指标:
    '助手一格的时间事实。有没有用量由这一格的用量字段表达'
    记录计时:bool
    步开始时间:object=None
    首令牌时间:object=None
    完成时间:object=None

    def 计时明细(自身)->tuple:
        '首 token 与解码毫秒。计时不全或次序不对时是空元组'
        if not 自身.记录计时:
            return ()
        开始=自身.步开始时间
        首=自身.首令牌时间
        完成=自身.完成时间
        for 项 in (开始,首,完成):
            if 是否有限数(项) is not True:
                return ()
        if 首<开始 or 完成<首:
            return ()
        return (首-开始,完成-首)

    def 总时长标签(自身)->str:
        '从步开始到完成的时长标签。缺一段就说明缺哪一段'
        if not 自身.记录计时:
            return '未记录'
        if 自身.步开始时间 is None:
            return '步骤开始时间不可用'
        if 自身.完成时间 is None:
            return '等待中'
        return 时长格式.紧凑(max(0,自身.完成时间-自身.步开始时间))


@数据类(frozen=True)
class 结果摘要:
    '工具结果的一行摘要与可选 Markdown 预览'
    文本:str
    预览:str|None=None

    @classmethod
    def 从内容(类,内容:tuple|list,出错:bool,错误:object)->结果摘要:
        '错误码、首段文本或图片计数'
        if 出错:
            码=错误.get('code') if isinstance(错误,dict) else None
            return 类(文本=码 if 码 is not None else 'error')
        块列=内容块列(内容)
        首段=块列.首个非空文本()
        if 首段 is not None:
            return 类(文本='',预览=首段)
        图片=块列.图片数()
        if 图片>0:
            return 类(文本='图片 ×'+str(图片))
        return 类(文本='无输出')


@数据类(frozen=True)
class 概述行:
    '详情概述表的一行'
    名称:str
    取值:object
    错误:bool=False


class 内容块列:
    '一段原始内容块列表的读取。块是会话线载荷，键名照旧'
    def __init__(自身,块列:tuple|list):
        '收下这一段块，块本身不复制'
        自身.块列=tuple(块列)

    def 图片数(自身)->int:
        '内容里的图片块个数'
        return sum(1 for 块 in 自身.块列 if isinstance(块,dict) and 块.get('type')=='image')

    def 文件数(自身)->int:
        '内容里的文件块个数'
        return sum(1 for 块 in 自身.块列 if isinstance(块,dict) and 块.get('type')=='file')

    def 文本(自身)->str:
        '拼接全部文本块'
        段=[]
        for 块 in 自身.块列:
            if isinstance(块,dict) and 块.get('type')=='text' and isinstance(块.get('text'),str):
                段.append(块['text'])
        return '\n'.join(段)

    def 首段文本(自身)->str|None:
        '第一块文本，可能是空串；没有则 None'
        for 块 in 自身.块列:
            if isinstance(块,dict) and 块.get('type')=='text' and isinstance(块.get('text'),str):
                return 块['text']
        return None

    def 首个非空文本(自身)->str|None:
        '第一块非空文本；没有则 None'
        for 块 in 自身.块列:
            if isinstance(块,dict) and 块.get('type')=='text' and isinstance(块.get('text'),str) and 块['text']!='':
                return 块['text']
        return None

    def 全是工具增减(自身)->bool:
        '非空，且每块都是工具增减'
        if len(自身.块列)==0:
            return False
        for 块 in 自身.块列:
            if not isinstance(块,dict) or 块.get('type') not in ('tool-addition','tool-removal'):
                return False
        return True

    def 工具增减名单(自身)->tuple:
        '工具增减块里的工具名，按增减分开'
        新增=[]
        移除=[]
        for 块 in 自身.块列:
            if 块.get('type')=='tool-addition':
                新增.append(块.get('toolName'))
            elif 块.get('type')=='tool-removal':
                移除.append(块.get('toolName'))
        return 新增,移除

    def 源块列(自身)->tuple:
        '按源顺序收成源块'
        return tuple(源块.从原始(块) for 块 in 自身.块列)

    @staticmethod
    def 详情文本(内容:tuple|list,出错:bool,错误:object)->str:
        '错误名与码、文本块或整份 JSON'
        if 出错:
            if not isinstance(错误,dict):
                return 'error'
            return str(错误.get('name'))+': '+str(错误.get('code'))
        块列=内容块列(内容)
        文本=块列.文本()
        if 文本!='':
            return 文本
        图片=块列.图片数()
        if 图片>0:
            return '图片 ×'+str(图片)
        全空=True
        for 块 in 内容:
            if not isinstance(块,dict) or 块.get('type')!='text' or (isinstance(块.get('text'),str) and 块['text']!=''):
                全空=False
                break
        if len(内容)==0 or 全空:
            return '无输出'
        return json.dumps(内容,indent=2,ensure_ascii=False)


@数据类(frozen=True)
class 助手块:
    '助手内容的一块。每个变体一个类型，消费方按 isinstance 分支'
    种类:str='other'

    @classmethod
    def 从线块(类,值:object)->助手块:
        '把助手内容块或流式块收成变体。认不出的按其他块'
        if not isinstance(值,dict):
            return 其他块(块=值)
        种类=值.get('kind') if isinstance(值.get('kind'),str) else 值.get('type')
        if 种类=='text':
            return 文本块(文本=值.get('text') or '')
        if 种类=='reasoning':
            return 思考块(文本=值.get('text') or '')
        if 种类=='image':
            return 图片块(附件=值.get('attachment'))
        if 种类=='tool-call':
            调用标识=值['callId'] if isinstance(值.get('callId'),str) else 值.get('id')
            参数=值['argsRaw'] if isinstance(值.get('argsRaw'),str) else 值.get('arguments')
            return 工具调用块(调用标识=调用标识,名称=值.get('name'),参数原文=参数 or '')
        return 其他块(块=值)

    @classmethod
    def 列(类,内容:tuple|list)->tuple:
        '按源顺序把定稿助手内容收成变体'
        return tuple(类.从线块(块) for 块 in 内容)

    @staticmethod
    def 空(块类型:object)->助手块:
        '按流式块种类播种空块'
        if 块类型=='text':
            return 文本块()
        if 块类型=='reasoning':
            return 思考块()
        if 块类型=='tool-call':
            return 工具调用块()
        return 其他块()

    def 转源块(自身)->源块:
        '写回源块列表里的一项'
        raise NotImplementedError('助手块没有具体种类')

    def 可见(自身)->bool:
        '工具调用不算可见正文；空文本也不算'
        return True

    def 是令牌增量(自身)->bool:
        '这一块是否带可见模型输出，用来记首 token 时间'
        return False


@数据类(frozen=True)
class 文本块(助手块):
    '一段助手正文'
    文本:str=''
    种类:str='text'

    def 转源块(自身)->源块:
        '正文按 text 记'
        return 源块(种类='text',内容=自身.文本)

    def 可见(自身)->bool:
        '非空正文才可见'
        return 自身.文本.strip()!=''

    def 是令牌增量(自身)->bool:
        '非空正文算一次令牌增量'
        return 自身.文本!=''


@数据类(frozen=True)
class 思考块(助手块):
    '一段助手思考'
    文本:str=''
    种类:str='reasoning'

    def 转源块(自身)->源块:
        '思考按 thinking 记'
        return 源块(种类='thinking',内容=自身.文本)

    def 可见(自身)->bool:
        '非空思考才可见'
        return 自身.文本.strip()!=''

    def 是令牌增量(自身)->bool:
        '非空思考算一次令牌增量'
        return 自身.文本!=''


@数据类(frozen=True)
class 图片块(助手块):
    '一张图片附件'
    附件:object=None
    种类:str='image'

    def 转源块(自身)->源块:
        '图片带上附件'
        原文=源块.序列化({'type':'image','attachment':自身.附件})
        return 源块(种类='image',内容=原文,图片附件=自身.附件)


@数据类(frozen=True)
class 工具调用块(助手块):
    '一次工具调用。参数原文可能还在流式增长'
    调用标识:str|None=None
    名称:str|None=None
    参数原文:str=''
    种类:str='tool-call'

    def 转源块(自身)->源块:
        '调用按参数原文与调用身份记'
        return 源块(种类='tool-call',内容=自身.参数原文,调用标识=自身.调用标识,工具名=自身.名称)

    def 可见(自身)->bool:
        '工具调用不进正文'
        return False

    def 是令牌增量(自身)->bool:
        '参数或名字有增长才算令牌增量'
        return 自身.参数原文!='' or 自身.名称 is not None


@数据类(frozen=True)
class 其他块(助手块):
    '认不出的块。原文原样带着'
    块:object=None
    种类:str='other'

    def 转源块(自身)->源块:
        '认不出的块按原值序列化'
        return 源块.从原始(自身.块)


@数据类(frozen=True)
class 请求记录:
    '一次模型请求。用途区分助手请求与压缩请求'
    用途:str
    起始序号:object=None
    回合:object=None
    步号:object=None
    开始于:object=None
    完成于:object=None
    状态:str=运行态.等待
    错误:str|None=None
    错误码:str|None=None
    结果序号:object=None
    摘要:object=None
    原始输出:object=None
    提供方:str|None=None
    模型:str|None=None
    请求选项:object=None
    用量:轨迹用量|None=None
    提示:object=None
    提示变更:object=None
    重试:object=None
    最大重试:object=None
    重试延迟毫秒:object=None
    替换序号:object=None

    @property
    def 身份(自身)->str:
        '详情侧栏认这一次请求的键'
        if 自身.用途=='compaction':
            return 'compaction\u0000'+str(自身.起始序号)
        return 'assistant\u0000'+str(自身.回合)+'\u0000'+str(自身.步号)

    @property
    def 组名(自身)->str:
        '这一请求在账本里的组名'
        if 自身.用途=='compaction':
            return '压缩 '+str(自身.起始序号)
        return '第 '+str(自身.步号)+' 步'

    @property
    def 是否压缩(自身)->bool:
        '这一次请求是不是压缩'
        return 自身.用途=='compaction'

    def 步键(自身)->str:
        '助手请求按回合与步号对齐节点'
        return 轨迹键工具.步键(自身.回合,自身.步号)

    def 叠提示(自身,提示:object,提示变更:object,请求选项:object)->请求记录:
        '叠上这次请求实际用的提示快照与选项'
        return 替换字段(自身,提示=提示,提示变更=提示变更,请求选项=请求选项)

    def 改状态(自身,状态:str,完成于:object,错误:object,错误码:object)->请求记录:
        '改成失败或完成'
        return 替换字段(自身,状态=状态,完成于=完成于,错误=错误,错误码=错误码)

    def 补完成(自身,完成于:object)->请求记录:
        '只补上缺失的完成时刻'
        if 自身.完成于 is not None:
            return 自身
        return 替换字段(自身,完成于=完成于)

    def 补摘要(自身,结果序号:object,摘要:object,原始输出:object,提供方:object,模型:object,用量:轨迹用量|None)->请求记录:
        '记下压缩摘要与它带的提供方事实'
        return 替换字段(
            自身,结果序号=结果序号,摘要=摘要,原始输出=原始输出,
            提供方=提供方,模型=模型,用量=用量,
        )

    def 补替换序号(自身,替换序号:object)->请求记录:
        '记下压缩检查点在用户消息上的序号'
        return 替换字段(自身,替换序号=替换序号)

    def 错误说明(自身)->str|None:
        '认证失败与压缩中断换成中文，其余用记录原文'
        if 自身.错误码=='AUTH':
            return 'API 密钥无效'
        if 自身.错误=='trajectory.compaction-interrupted':
            return '上下文压缩在完成前被中断。'
        return 自身.错误

    def 概述行(自身)->tuple:
        '请求概述表里的状态、用途、提供方、模型、错误、重试与延迟'
        表=[概述行('状态',运行态.文本(自身.状态),自身.状态==运行态.错误)]
        if 自身.是否压缩:
            表.append(概述行('用途','压缩',False))
        if 自身.提供方 is not None:
            表.append(概述行('提供方',str(自身.提供方),False))
        if 自身.模型 is not None:
            表.append(概述行('模型',str(自身.模型),False))
        if 自身.错误 is not None:
            题='上次尝试错误' if 自身.状态!=运行态.错误 and 自身.重试 is not None else '错误'
            表.append(概述行(题,自身.错误说明() or '',自身.状态==运行态.错误))
        if 自身.重试 is not None:
            if 自身.最大重试 is None:
                文=str(自身.重试)
            else:
                文=str(自身.重试)+'/'+str(自身.最大重试)
            表.append(概述行('重试',文,False))
        if 自身.重试延迟毫秒 is not None:
            表.append(概述行('重试延迟',时长格式.紧凑(自身.重试延迟毫秒),False))
        return tuple(表)


@数据类(frozen=True)
class 请求行:
    '账本请求编号表的一行。请求为 None 表示助手节点没有配对的请求记录'
    序号:object
    回合:object
    步号:object
    编号:int
    请求:请求记录|None=None
    状态:str=运行态.完成
    开始于:object=None
    完成于:object=None
    错误:str|None=None
    错误码:str|None=None
    结果序号:object=None
    提供方:str|None=None
    模型:str|None=None
    请求选项:object=None
    用量:轨迹用量|None=None
    累计用量:轨迹用量|None=None

    @property
    def 是否压缩(自身)->bool:
        '这一行是不是压缩请求'
        return 自身.请求 is not None and 自身.请求.是否压缩

    @property
    def 组名(自身)->str:
        '这一行在账本里的组名'
        if 自身.是否压缩:
            return '压缩 '+str(自身.序号)
        return '第 '+str(自身.步号)+' 步'

    @property
    def 组键(自身)->str:
        '这一行的请求组键'
        return 轨迹键工具.请求键(自身.回合,自身.组名)

    @property
    def 身份(自身)->str:
        '详情侧栏认这一行的键'
        if 自身.是否压缩:
            return 'compaction\u0000'+str(自身.序号)
        return 'assistant\u0000'+str(自身.回合)+'\u0000'+str(自身.步号)

    def 错误说明(自身)->str|None:
        '认证失败与压缩中断换成中文，其余用记录原文'
        if 自身.错误码=='AUTH':
            return 'API 密钥无效'
        if 自身.错误=='trajectory.compaction-interrupted':
            return '上下文压缩在完成前被中断。'
        return 自身.错误

    def 概述行(自身)->tuple:
        '请求概述表里的状态、用途、提供方、模型、错误、重试与延迟'
        表=[概述行('状态',运行态.文本(自身.状态),自身.状态==运行态.错误)]
        if 自身.是否压缩:
            表.append(概述行('用途','压缩',False))
        if 自身.提供方 is not None:
            表.append(概述行('提供方',str(自身.提供方),False))
        if 自身.模型 is not None:
            表.append(概述行('模型',str(自身.模型),False))
        if 自身.错误 is not None:
            有重试=自身.请求 is not None and 自身.请求.重试 is not None
            题='上次尝试错误' if 自身.状态!=运行态.错误 and 有重试 else '错误'
            表.append(概述行(题,自身.错误说明() or '',自身.状态==运行态.错误))
        if 自身.请求 is not None and 自身.请求.重试 is not None:
            if 自身.请求.最大重试 is None:
                文=str(自身.请求.重试)
            else:
                文=str(自身.请求.重试)+'/'+str(自身.请求.最大重试)
            表.append(概述行('重试',文,False))
        if 自身.请求 is not None and 自身.请求.重试延迟毫秒 is not None:
            表.append(概述行('重试延迟',时长格式.紧凑(自身.请求.重试延迟毫秒),False))
        return tuple(表)


@数据类(frozen=True)
class 账本格:
    '账本里的一格。行摘要、详情侧栏与时间线都读它'
    序号:int
    种类:str
    文本:str=''
    身份:str|None=None
    源序号:object=None
    预览:str|None=None
    输入详情:str|None=None
    输出详情:str|None=None
    思考详情:str|None=None
    结构详情:str|None=None
    结果:str|None=None
    结果预览:str|None=None
    提示详情:object=None
    系统提示详情:str|None=None
    先前提示详情:object=None
    请求选项:object=None
    消息来源:object=None
    源块:tuple=()
    输出块:tuple=()
    时间秒:object=None
    开始于:object=None
    绝对时刻:object=None
    出错:bool=False
    调用标识:str|None=None
    工具名:str|None=None
    只请求:bool=False
    用量:轨迹用量|None=None
    指标:助手指标|None=None

    def 记录身份(自身)->str:
        '解析前置更旧投影记录后仍稳定的身份'
        if 自身.身份 is not None:
            return 自身.身份
        if 自身.调用标识 is not None:
            return 自身.种类+'\u0000call\u0000'+str(自身.调用标识)
        if 自身.源序号 is not None:
            return 自身.种类+'\u0000seq\u0000'+str(自身.源序号)
        return 自身.种类+'\u0000index\u0000'+str(自身.序号)

    def 状态(自身)->str:
        '这一格的运行态'
        if 自身.出错:
            return 运行态.错误
        if 自身.种类=='compacted' and 自身.时间秒 is None:
            return 运行态.等待
        if 自身.指标 is not None and 自身.指标.完成时间 is None:
            return 运行态.等待
        if 自身.种类 in ('tool','subtool') and 自身.输出详情 is None:
            return 运行态.等待
        return 运行态.完成

    def 状态文(自身)->str:
        '这一格运行态的中文'
        return 运行态.文本(自身.状态())

    def 是否仅工具调用(自身)->bool:
        '助手只有工具调用占位'
        return 自身.种类=='message' and not 自身.输出详情 and not 自身.思考详情 and 自身.文本=='仅工具调用'

    def 种类名(自身)->str:
        '这一格在界面上的种类名。认不出的种类原样交回'
        return 账本种类名.get(自身.种类,自身.种类)

    def 种类类(自身)->str:
        '这一格的颜色类名。认不出的种类没有'
        return 账本种类类.get(自身.种类,'')

    def 时长文(自身)->str:
        '这一格的时长标签'
        return 时长格式.秒(自身.时间秒)

    def 换序号(自身,序号:int)->账本格:
        '换一个序号，其余不动'
        return 替换字段(自身,序号=序号)

    def 换时间秒(自身,时间秒:object,开始于:object)->账本格:
        '换上时长与起点'
        return 替换字段(自身,时间秒=时间秒,开始于=开始于)

    def 附绝对(自身,绝对时刻:object)->账本格:
        '挂上这一格在时间线上的绝对时刻'
        return 替换字段(自身,绝对时刻=绝对时刻)

    def 附结构(自身,结构详情:str)->账本格:
        '挂上调用时的工具 schema 原文'
        return 替换字段(自身,结构详情=结构详情)

    def 换结果文(自身,结果:str|None,结果预览:str|None)->账本格:
        '换上结果摘要与它的 Markdown 预览'
        return 替换字段(自身,结果=结果,结果预览=结果预览)

    def 换列表文字(自身,文本:str,预览:str|None)->账本格:
        '换上列表那一段文字与它的 Markdown 预览'
        return 替换字段(自身,文本=文本,预览=预览)

    def 附调用(自身,工具名:str,参数原文:str)->账本格:
        '工具格的调用名与参数原文。列表文字与预览都按调用名算'
        结果=替换字段(自身,工具名=工具名,输入详情=参数原文,文本=工具名)
        if 参数原文!='':
            return 替换字段(结果,预览=参数原文)
        return 结果

    def 附结果(自身,结果格:账本格)->账本格:
        '把配对的结果并进这一格：输出、块、摘要、错误与时长'
        return 替换字段(
            自身,
            输出详情=结果格.输出详情,输出块=结果格.输出块,
            结果=结果格.结果,结果预览=结果格.结果预览,
            出错=结果格.出错,时间秒=结果格.时间秒,开始于=结果格.开始于,
            绝对时刻=结果格.绝对时刻,
        )

    def 概述行(自身)->tuple:
        '详情概述表里这一格的状态、令牌与时长'
        行=[概述行('状态',自身.状态文(),自身.出错)]
        if 自身.种类=='message':
            输出=None if 自身.用量 is None else 自身.用量.输出
            行.append(概述行('Token','—' if 输出 is None else str(输出)+' tok',False))
        if 自身.种类 in ('user','context','compacted','tool','subtool'):
            行.append(概述行('时长',自身.时长文(),False))
        return tuple(行)

    @classmethod
    def 从输入节点(类,节点:object,序号:int,种类:str)->账本格:
        '用户、转向与上下文三种节点共用的一格。全是工具增减时收成一句摘要'
        块列=内容块列(节点.内容 or ())
        时刻=轨迹时长工具.有限时间(节点.时刻)
        if 节点.种类=='context' and 块列.全是工具增减():
            return 类.工具增减格(块列,节点,序号,时刻)
        预览=块列.首段文本()
        图片=块列.图片数()
        文件=块列.文件数()
        附件=[]
        if 图片>0:
            附件.append('图片 ×'+str(图片))
        if 文件>0:
            附件.append('文件 ×'+str(文件))
        return 类(
            序号=序号,种类=种类,文本=' · '.join(附件),源序号=节点.序号,
            预览=None if 预览 is None or 预览=='' else 预览,
            输入详情=块列.文本(),消息来源=节点.来源,源块=块列.源块列(),
            时间秒=0,开始于=时刻,绝对时刻=时刻,
        )

    @classmethod
    def 工具增减格(类,块列:内容块列,节点:object,序号:int,时刻:object)->账本格:
        '整段都是工具增减时的一句摘要，多项再把名单放进详情'
        新增,移除=块列.工具增减名单()
        单个=块列.块列[0] if len(块列.块列)==1 else None
        if len(新增)>0 and len(移除)>0:
            摘要='新增 '+str(len(新增))+' 个，移除 '+str(len(移除))+' 个'
        elif len(新增)>0:
            摘要='新增 '+str(len(新增))+' 个'
        else:
            摘要='移除 '+str(len(移除))+' 个'
        if 单个 is None:
            文本='工具已更新 · '+摘要
        elif 单个.get('type')=='tool-addition':
            文本='已添加工具：'+str(单个.get('toolName') or '')
        else:
            文本='已移除工具：'+str(单个.get('toolName') or '')
        详情=None
        if 单个 is None:
            行=[]
            if len(新增)>0:
                行.append('新增：'+', '.join(str(名) for 名 in 新增))
            if len(移除)>0:
                行.append('移除：'+', '.join(str(名) for 名 in 移除))
            详情='\n'.join(行)
        工具块列=tuple(源块(种类=str(块.get('type')),内容=str(块.get('toolName') or '')) for 块 in 块列.块列)
        return 类(
            序号=序号,种类='context',文本=文本,源序号=节点.序号,输入详情=详情,
            源块=工具块列,时间秒=0,开始于=时刻,绝对时刻=时刻,
        )

    @classmethod
    def 系统格(类,序号:int,标签:str,变更序号:object,时刻:object,提示:object=None,系统提示:object=None,先前提示:object=None,请求选项:object=None)->账本格:
        '系统提示或工具目录的一次变更。提示快照来自对话服务的检视结果'
        return 类(
            序号=序号,种类='system',文本=标签,源序号=变更序号,时间秒=0,
            开始于=时刻,绝对时刻=时刻,
            提示详情=提示,系统提示详情=系统提示,先前提示详情=先前提示,
            请求选项=请求选项,
        )

    @classmethod
    def 只请求格(类,序号:int,请求:请求记录)->账本格:
        '一次没有可见记录的助手请求，只在账本里留一个分隔锚点'
        开始=轨迹时长工具.有限时间(请求.开始于)
        完成=轨迹时长工具.有限时间(请求.完成于)
        return 类(
            序号=序号,种类='message',文本='',源序号=请求.起始序号,只请求=True,
            时间秒=轨迹时长工具.秒差(请求.完成于,请求.开始于),开始于=开始,
            绝对时刻=完成 if 完成 is not None else 开始,出错=请求.状态==运行态.错误,
        )

    @classmethod
    def 压缩格(类,序号:int,请求:请求记录)->账本格:
        '一次上下文压缩请求。中断标记换成中文说明'
        if 请求.状态==运行态.等待:
            文本='正在压缩上下文…'
        elif 请求.状态==运行态.错误:
            if 请求.错误=='trajectory.compaction-interrupted':
                文本='上下文压缩在完成前被中断。'
            elif 请求.错误 is not None:
                文本=str(请求.错误)
            else:
                文本='上下文压缩失败'
        elif 请求.摘要 is None:
            文本='上下文已压缩'
        else:
            文本=''
        原始=请求.原始输出 if 请求.原始输出 is not None else 请求.摘要
        思考=''
        if isinstance(原始,list):
            段=[]
            for 块 in 原始:
                if isinstance(块,dict) and 块.get('type')=='reasoning' and isinstance(块.get('text'),str):
                    段.append(块['text'])
            思考='\n'.join(段)
        预览=None
        输出详情=None
        输出块=()
        if isinstance(请求.摘要,list):
            摘要块=内容块列(请求.摘要)
            if 请求.状态==运行态.完成:
                预览=摘要块.首段文本()
            输出详情=摘要块.文本()
            输出块=摘要块.源块列()
        源块列=() if not isinstance(原始,list) else 内容块列(原始).源块列()
        return 类(
            序号=序号,种类='compacted',文本=文本,源序号=请求.起始序号,
            预览=预览,输出详情=输出详情,输出块=输出块,
            思考详情=None if 思考=='' else 思考,源块=源块列,
            时间秒=轨迹时长工具.秒差(请求.完成于,请求.开始于),
            开始于=轨迹时长工具.有限时间(请求.开始于),
            绝对时刻=轨迹时长工具.有限时间(请求.开始于),
            出错=请求.状态==运行态.错误,用量=请求.用量,
        )

    @classmethod
    def 助手格(类,序号:int,回合:object,步号:object,事件序号:object,时刻:object,块列:tuple|list,用量:轨迹用量|None,指标:助手指标|None,打断:bool,时间秒:object=None)->账本格:
        '一条助手消息：正文摘要、思考、源块与用量'
        变体列=[助手块.从线块(块) for 块 in 块列]
        消息段=[]
        思考段=[]
        工具数=0
        图片数=0
        for 块 in 变体列:
            if isinstance(块,文本块):
                if 块.文本!='':
                    消息段.append(块.文本)
            elif isinstance(块,思考块):
                if 块.文本!='':
                    思考段.append(块.文本)
            elif isinstance(块,工具调用块):
                工具数+=1
            elif isinstance(块,图片块):
                图片数+=1
        消息文本='\n\n'.join(消息段)
        思考文本='\n\n'.join(思考段)
        if 消息文本!='' or 思考文本!='':
            摘要=''
        elif 工具数>0:
            摘要='仅工具调用'
        else:
            摘要='图片 ×'+str(图片数) if 图片数>0 else ''
        return 类(
            序号=序号,种类='message',
            身份='assistant\u0000'+str(回合)+'\u0000'+str(步号),
            源序号=事件序号,文本=摘要,
            预览=消息文本 if 消息文本!='' else (思考文本 if 思考文本!='' else None),
            输出详情=None if 消息文本=='' else 消息文本,
            思考详情=None if 思考文本=='' else 思考文本,
            源块=tuple(块.转源块() for 块 in 变体列),
            时间秒=时间秒,开始于=None if 指标 is None else 轨迹时长工具.有限时间(指标.步开始时间),
            绝对时刻=轨迹时长工具.有限时间(时刻),
            出错=打断,用量=用量,指标=指标,
        )

    @classmethod
    def 工具调用格(类,序号:int,种类:str,调用标识:object,工具名:object,参数原文:object,调用文本:str)->账本格:
        '一次工具调用；配对的结果另用 附结果 并进来'
        return 类(
            序号=序号,种类=种类,调用标识=调用标识,工具名=工具名,
            文本=调用文本,输入详情=参数原文,
        )


@数据类(frozen=True)
class 账本记录:
    '展平后的一行：所属轮次、组、格与可选的折叠摘要'
    回合:object
    段:int
    组名:str
    组首:bool
    轮首:bool
    轮末:bool
    格:账本格
    折叠摘要:str|None=None
    折叠种类:str|None=None

    @property
    def 组键(自身)->str:
        '这一行所属的请求组键'
        return 轨迹键工具.请求键(自身.回合,自身.组名)

    @property
    def 已收起(自身)->bool:
        '这一行是不是一条折叠摘要'
        return 自身.折叠摘要 is not None

    def 换格(自身,格:账本格)->账本记录:
        '换成另一份格，标记不动'
        return 替换字段(自身,格=格)

    def 换标记(自身,组首:bool,轮首:bool,轮末:bool)->账本记录:
        '重算组与轮的边界标记'
        return 替换字段(自身,组首=组首,轮首=轮首,轮末=轮末)

    def 折叠为(自身,摘要:str,种类:str,轮末:bool)->账本记录:
        '收成一条折叠摘要行'
        return 替换字段(自身,组首=False,轮首=False,轮末=轮末,折叠摘要=摘要,折叠种类=种类)

    def 概述行(自身)->tuple:
        '详情概述表里这一行的状态、令牌与时长'
        return 自身.格.概述行()


@数据类(frozen=True)
class 账本组:
    '一轮里的一个组：标题与格列。描述按格列现算，不另存一份'
    标题:str
    格列:tuple=()

    @property
    def 描述(自身)->str|None:
        '组墙钟与工具直方图；两样都没有时是 None'
        时刻列=[]
        for 格 in 自身.格列:
            if 格.绝对时刻 is None:
                continue
            时刻列.append(格.绝对时刻)
            if 格.种类=='tool' and 格.时间秒 is not None:
                时刻列.append(格.绝对时刻+格.时间秒*1000)
        段=[]
        if len(时刻列)>=2:
            秒=轨迹时长工具.秒差(max(时刻列),min(时刻列))
            if 秒 is not None:
                段.append(时长格式.秒(秒))
        elif len(时刻列)==1:
            for 格 in 自身.格列:
                if 格.绝对时刻==时刻列[0] and 格.时间秒 is not None:
                    段.append(时长格式.秒(格.时间秒))
                    break
        工具计数={}
        for 格 in 自身.格列:
            if 格.工具名 is None or 格.种类!='tool':
                continue
            工具计数[格.工具名]=工具计数.get(格.工具名,0)+1
        for 名,数 in 工具计数.items():
            段.append(名+'×'+str(数) if 数>1 else 名)
        if len(段)==0:
            return None
        return ' '.join(段)

    def 附结构(自身,模式表:object)->账本组:
        '按调用标识把 schema 原文挂到各格上'
        if not isinstance(模式表,dict):
            return 自身
        格列=[]
        for 格 in 自身.格列:
            模式=None if 格.调用标识 is None else 模式表.get(格.调用标识)
            if 模式 is not None:
                格=格.附结构(源块.序列化(模式))
            格列.append(格)
        return 替换字段(自身,格列=tuple(格列))


@数据类(frozen=True)
class 账本轮次:
    '一份账本轮次：回合号与组列。回合为 None 表示轮间的独立压缩'
    回合:object
    组列:tuple=()

    @property
    def 首格下标(自身)->int|float:
        '这一轮第一格的序号；没有格时排在最后'
        最小=None
        for 组 in 自身.组列:
            for 格 in 组.格列:
                if 最小 is None or 格.序号<最小:
                    最小=格.序号
        if 最小 is None:
            return float('inf')
        return 最小

    @property
    def 最大格下标(自身)->int:
        '这一轮最后一格的序号；没有格时是 0'
        最大=0
        for 组 in 自身.组列:
            for 格 in 组.格列:
                最大=max(最大,格.序号)
        return 最大

    def 格列(自身)->tuple:
        '按组顺序摊平这一轮的全部格'
        格列=[]
        for 组 in 自身.组列:
            格列.extend(组.格列)
        return tuple(格列)

    def 附结构(自身,模式表:object)->账本轮次:
        '把 schema 原文挂到每个组上'
        return 替换字段(自身,组列=tuple(组.附结构(模式表) for 组 in 自身.组列))

