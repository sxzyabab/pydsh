'账本记录的行处理：展平、折叠、检索索引与说明文字'
from __future__ import annotations
lazy from dataclasses import dataclass
lazy from ..支撑.轨迹记录 import (
    账本记录,账本格,运行态,账本种类名,账本种类类,时长格式,请求行,
)
lazy from ..支撑.复制代码 import 压缩中断错误#压缩打断标记
lazy from ..支撑.轨迹预览 import 轨迹预览#单行预览
lazy from ..节点定义.代码程序 import 代码程序,编程工具调用名#PTC

__all__=[
    '详情标签项','工具部件','轨迹表规格','记录索引','记录折叠','记录说明',
    '列宽工具','记录运行态','请求标签','系统提示标签','系统更新标签','文标签',
]

#跨边界：这两句交给 Markdown 组件的份额，键名随它的协议
文标签={'code':{'copyLabel':'复制','copiedLabel':'复制成功'},'footnotes':'脚注'}


@dataclass(frozen=True)
class 详情标签项:
    '详情侧栏的一个标签页：标识与中文名'
    标识:str
    名称:str


@dataclass(frozen=True)
class 工具部件:
    '工具格列表文字的拆解：是否代码程序、工具名与参数'
    是程序:bool
    名称:str
    参数:str|None=None


系统提示标签=(
    详情标签项(标识='system-prompt',名称='系统提示词'),
    详情标签项(标识='tools',名称='工具'),
)
系统更新标签=(详情标签项(标识='diff',名称='差异'),)+系统提示标签
请求标签=(
    详情标签项(标识='overview',名称='概述'),
    详情标签项(标识='options',名称='选项'),
    详情标签项(标识='usage',名称='用量'),
    详情标签项(标识='timing',名称='计时'),
)


class 轨迹表规格:
    '账本的固定阈值与固定宽度。宽度是相对分栏的换算常量'
    更早加载=48
    虚拟化=100
    详情最小宽=320
    详情最大宽=720
    表最小宽=280
    工具请求占比=0.58
    工具请求最小宽=180
    工具请求最大宽=480
    默认工具请求占比=0.36
    默认工具请求偏移=56


class 记录索引:
    '展平记录、边界索引与请求编号'
    @staticmethod
    def 展平(轮次列:tuple)->tuple:
        '按展示顺序展平轮次组'
        记录=[]
        for 段,轮次 in enumerate(轮次列):
            段内第一=True
            本段=[]
            for 组 in 轮次.组列:
                for 位,格 in enumerate(组.格列):
                    轮次开始=(
                        段内第一 and not 格.只请求 and 格.种类!='system'
                        and (格.种类!='compacted' or 轮次.回合 is None)
                    )
                    if 轮次开始:
                        段内第一=False
                    本段.append(账本记录(
                        回合=轮次.回合,段=段,组名=组.标题,
                        组首=位==0,轮首=轮次开始,轮末=False,格=格,
                    ))
            if len(本段)>0:
                本段[-1]=本段[-1].换标记(本段[-1].组首,本段[-1].轮首,True)
            记录.extend(本段)
        return tuple(记录)

    @staticmethod
    def 过滤(记录列:tuple,命中:set)->tuple:
        '只保留匹配下标，并重算组、轮边界'
        留下=[]
        for 记录 in 记录列:
            if 记录.格.只请求 or 记录.格.序号 not in 命中:
                continue
            留下.append(记录.换标记(False,False,False))

        #按新的邻居重算组与轮的边界
        已开始=set()
        for 位,记录 in enumerate(留下):
            上一=留下[位-1] if 位>0 else None
            下一=留下[位+1] if 位+1<len(留下) else None
            组首=上一 is None or 上一.段!=记录.段 or 上一.组名!=记录.组名
            轮首=(
                记录.段 not in 已开始 and 记录.格.种类!='system'
                and (记录.格.种类!='compacted' or 记录.回合 is None)
            )
            if 轮首:
                已开始.add(记录.段)
            轮末=下一 is None or 下一.段!=记录.段
            留下[位]=记录.换标记(组首,轮首,轮末)
        return tuple(留下)

    @staticmethod
    def 请求边界(记录列:tuple,请求组:set)->dict:
        '每个请求组第一条可见边界'
        边界={}
        for 记录 in 记录列:
            if 记录.组键 not in 请求组 or 记录.组键 in 边界:
                continue
            if 记录.格.种类 in ('user','context'):
                continue
            边界[记录.组键]=记录.格.序号
        return 边界

    @staticmethod
    def 请求编号(编号列:tuple)->dict:
        '组键到编号'
        编号={}
        for 行 in 编号列:
            编号[行.组键]=行.编号
        return 编号

    @staticmethod
    def 边界游程(记录列:tuple,请求组:set)->dict:
        '连续请求分隔符的偏移'
        偏移={}
        游程=0
        for 记录 in 记录列:
            if 记录.格.只请求:
                偏移[记录.格.序号]=游程
                游程+=1
                continue
            if 游程>0 and 记录.组首 and 记录.组键 in 请求组:
                偏移[记录.格.序号]=游程
            游程=0
        return 偏移


class 记录折叠:
    '把轮次内容或助手下的工具调用收成一条摘要行'
    @staticmethod
    def 轮次摘要(记录列:tuple|list,请求组:set)->str:
        '步数和工具调用'
        步=set()
        for 记录 in 记录列:
            if 记录.组键 in 请求组:
                步.add(记录.组键)
        调用=sum(1 for 记录 in 记录列 if 记录.格.种类 in ('tool','subtool'))
        return str(len(步))+' 个步骤 · '+str(调用)+' 个工具调用'

    @staticmethod
    def 轮次(记录列:tuple,收起轮次:set,请求组:set)->tuple:
        '折叠轮次内容为摘要行'
        #先按轮次把记录归堆
        按轮={}
        for 记录 in 记录列:
            if 记录.回合 is None:
                continue
            按轮.setdefault(记录.回合,[]).append(记录)

        #收起的轮次只留头一行，并在后面补摘要
        输出=[]
        for 记录 in 记录列:
            if 记录.回合 is None or 记录.回合 not in 收起轮次:
                输出.append(记录)
                continue
            本轮=按轮.get(记录.回合) or [记录]
            if 记录.格.只请求 or 记录.格.种类=='system':
                输出.append(记录)
                continue
            内容=[项 for 项 in 本轮 if not 项.格.只请求 and 项.格.种类!='system']
            if len(内容)<=1:
                输出.append(记录)
                continue
            if 记录.格.序号!=内容[0].格.序号:
                continue
            输出.append(记录.换标记(记录.组首,记录.轮首,False))
            输出.append(记录.折叠为(
                记录折叠.轮次摘要(内容[1:],请求组),'turn',True,
            ))
        return tuple(输出)

    @staticmethod
    def 助手工具摘要(记录列:list)->str:
        '工具调用数和名字'
        名称=[]
        for 记录 in 记录列:
            文本=记录.格.文本 or ''
            位=文本.find(' · ')
            名=文本 if 位==-1 else 文本[:位]
            if 名!='' and 名 not in 名称:
                名称.append(名)
        摘要=str(len(记录列))+' 个工具调用'
        if len(名称)>0:
            return 摘要+' · '+', '.join(名称)
        return 摘要

    @staticmethod
    def 助手(记录列:tuple,收起助手:set)->tuple:
        '折叠助手下的工具调用'
        输出=[]
        位=0
        while 位<len(记录列):
            记录=记录列[位]
            输出.append(记录)
            if 记录.格.种类!='message' or 记录.格.记录身份() not in 收起助手:
                位+=1
                continue

            #把紧跟着的工具调用收成一段
            调用=[]
            下=位+1
            while 下<len(记录列):
                候选=记录列[下]
                if 候选.折叠摘要 is not None or 候选.格.种类 not in ('tool','subtool'):
                    break
                调用.append(候选)
                下+=1
            if len(调用)==0:
                位+=1
                continue

            #助手行不再标轮末，后面补一条工具摘要
            输出[-1]=记录.换标记(记录.组首,记录.轮首,False)
            输出.append(记录.折叠为(
                记录折叠.助手工具摘要(调用),'assistant',调用[-1].轮末,
            ))
            位=下
        return tuple(输出)


class 记录说明:
    '一行记录与它的详情标签在界面上的文字'
    @staticmethod
    def 展示(格:账本格)->str:
        '列表主说明'
        if 格.是否仅工具调用():
            return ''
        程序=代码程序.从格(格)
        if 程序 is not None:
            return 编程工具调用名+' · '+(' '.join(程序.说明.split()))
        if 格.预览 is not None:
            预览=轨迹预览.文本(格.预览)
            if 格.文本=='':
                return 预览
            if 预览=='':
                return 格.文本 or ''
            return (格.文本 or '')+' · '+预览
        if 格.文本:
            return 格.文本
        if 格.种类 in ('user','context'):
            原文=格.输入详情
        elif 格.种类=='message':
            原文=格.输出详情 if 格.输出详情 is not None else 格.思考详情
        else:
            原文=None
        if 原文 is None:
            return ''
        return 轨迹预览.文本(原文)

    @staticmethod
    def 结果(格:账本格)->str|None:
        '结果预览'
        if 格.结果预览 is None:
            return 格.结果
        return 轨迹预览.文本(格.结果预览)

    @staticmethod
    def 拆部件(格:账本格,文本:str)->工具部件|None:
        '拆工具名和参数'
        if 格.种类 not in ('tool','subtool'):
            return None
        位=文本.find(' · ')
        if 位==-1:
            return 工具部件(是程序=格.工具名==编程工具调用名,名称=文本)
        return 工具部件(
            是程序=格.工具名==编程工具调用名,
            名称=文本[:位],
            参数=文本[位+3:],
        )

    @staticmethod
    def 请求错误说明(请求:请求行|object)->str|None:
        '认证失败和压缩打断换成中文，其余用记录原文'
        if 请求.错误码=='AUTH':
            return 'API 密钥无效'
        if 请求.错误==压缩中断错误:
            return '上下文压缩在完成前被中断。'
        return 请求.错误

    @staticmethod
    def 详情标签(格:账本格)->tuple:
        '按记录种类给出标签页'
        if 格.种类=='system':
            if 格.提示详情 is None and 格.系统提示详情 is not None:
                return (系统提示标签[0],)
            if 格.先前提示详情 is None:
                return 系统提示标签
            return 系统更新标签
        if 格.种类=='compacted':
            return (
                详情标签项(标识='overview',名称='概述'),
                详情标签项(标识='raw',名称='原始输出'),
            )
        if 格.种类 in ('user','context','message'):
            标签=[
                详情标签项(标识='overview',名称='概述'),
                详情标签项(标识='rendered',名称='预览'),
                详情标签项(标识='raw',名称='原始内容'),
            ]
            if 格.消息来源 is not None:
                标签.append(详情标签项(标识='source',名称='来源'))
            return tuple(标签)
        标签=[详情标签项(标识='overview',名称='概述')]
        if 格.输入详情:
            标签.append(详情标签项(
                标识='input',名称='代码' if 代码程序.从格(格) is not None else '参数',
            ))
        if 格.输出详情 or 代码程序.从格(格) is not None:
            标签.append(详情标签项(标识='output',名称='结果'))
        标签.append(详情标签项(标识='schema',名称='结构'))
        标签.append(详情标签项(标识='timing',名称='计时'))
        return tuple(标签)


class 列宽工具:
    '详情分栏与工具请求栏的宽度换算'
    @staticmethod
    def 钳制详情宽(宽度:object,分栏宽:object)->int:
        '把详情宽钳在分栏可用区间'
        最大=max(轨迹表规格.详情最小宽,min(轨迹表规格.详情最大宽,分栏宽-轨迹表规格.表最小宽))
        return round(min(max(宽度,轨迹表规格.详情最小宽),最大))

    @staticmethod
    def 默认工具请求宽(分栏宽:object)->object:
        '按默认占比推导工具请求栏宽'
        return min(
            max(
                分栏宽*轨迹表规格.默认工具请求占比-轨迹表规格.默认工具请求偏移,
                轨迹表规格.工具请求最小宽,
            ),
            轨迹表规格.工具请求最大宽,
        )


class 记录运行态:
    '一行记录当前是等待、失败还是完成'
    @staticmethod
    def 状态(记录:账本记录)->str:
        '记录运行态'
        return 记录.格.状态()

    @staticmethod
    def 标签(状态:str)->str:
        '状态的中文'
        return 运行态.文本(状态)


################################ 公开别名 ################################
种类名=账本种类名
种类类=账本种类类

