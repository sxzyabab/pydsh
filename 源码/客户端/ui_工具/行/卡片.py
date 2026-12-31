'''行内的三张无状态卡：退出码角标、提问记录卡与详情卡。

三个都只算描述、不建节点、不订阅，所以是纯描述而不是组件。
'''
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from pywebbridge.元素 import button,dd,details,div,dl,dt,li,p,span,summary,ul
lazy from ...ui_基础界面组件 import icons,markdown,原语控件
lazy from .样式_退出代码角标 import 样式模块 as 角标样式,所有样式 as 角标所有样式
lazy from .样式_询问问题卡片 import 样式模块 as 问答样式,所有样式 as 问答所有样式
lazy from .样式_工具详情 import 样式模块 as 详情样式,所有样式 as 详情所有样式
if 仅类型检查:
    from ..模型.提问 import 提问卡
    from ..模型.详情形状 import 详情卡,详情项,详情位置

__all__=[
    '退出码角标','提问卡节点','详情卡节点','详情正文类名',
    '角标样式','角标所有样式','问答样式','问答所有样式','详情样式','详情所有样式',
]

详情正文类名='detailsBodyWrap'
加号='+'
减号='−'
状态分隔=' → '
变更分隔=' · '
复制文字='复制'
分组类名='group'
未变类名='unchanged'
已完成值='completed'
进行中值='in_progress'
变更新增='added'
变更移除='removed'
变更更新='updated'
中性语气='neutral'
角标附加类='badge'
空态说明=''
未答种类='unanswered'
已答种类='answered'


################################ 退出码角标 ################################

class 退出码角标:
    '行尾的退出状态角标。文字缺席时只画点'

    @staticmethod
    def 造(文字:str|None)->object:
        '一枚角标：失败点在字前，语气固定中性'
        return 原语控件.按钮.胶囊标记(
            子节点=[
                span({'class':'dot','aria-hidden':'true','data-dsh-css':角标样式}),
                '' if 文字 is None else str(文字),
            ],
            附加类=角标附加类,
            额外属性={'data-tone':中性语气,'data-dsh-css':角标样式},
        )


################################ 提问记录卡 ################################

class 提问卡节点(div):
    '提问记录卡。未答画判定与问题列，已答画问答对'

    def __init__(自身,规格:提问卡):
        '按未答与否选两种布局之一'
        子=(自身.计算未答(规格.判定,规格.问答列) if 规格.未答
            else 自身.计算已答(规格.问答列,规格.跳过文))
        super().__init__({
            'class':'card',
            'data-dsh-css':问答样式,
            'data-kind':未答种类 if 规格.未答 else 已答种类,
        },*子)

    @staticmethod
    def 计算未答(判定:str,问答列:tuple)->list:
        '判定一句，下面一列问题'
        项=[]
        for 问答 in 问答列:
            项.append(li({'class':'unansweredQuestion','data-dsh-css':问答样式},问答.问题))
        return [
            p({'class':'verdict','data-dsh-css':问答样式},判定),
            ul({'class':'questionList','data-dsh-css':问答样式},*项),
        ]

    @staticmethod
    def 计算答案(答案列:tuple,跳过文:str)->list:
        '没答过就是跳过说明，否则逐条列答案'
        if len(答案列)==0:
            return [span({'class':'skipped','data-dsh-css':问答样式},跳过文)]
        答=[]
        for 答案 in 答案列:
            答.append(span({'class':'answerLine','data-dsh-css':问答样式},答案))
        return 答

    @classmethod
    def 计算已答(类,问答列:tuple,跳过文:str)->list:
        '每组一对 问题/答案'
        行=[]
        for 问答 in 问答列:
            行.append(div(
                {'class':'item','data-dsh-css':问答样式},
                dt({'class':'question','data-dsh-css':问答样式},问答.问题),
                dd({'class':'answer','data-dsh-css':问答样式},
                    *类.计算答案(问答.答案列,跳过文)),
            ))
        return 行


################################ 详情卡 ################################

class 详情卡节点(div):
    '''一张详情卡。空列表用空态说明，未变化的条目收进一个折叠组。

    打开文件是点路径时的回调，缺席时路径只当文字。'''

    def __init__(自身,材料:详情卡,可检视:bool=False,打开文件:可调用|None=None):
        '卡属性、卡顶说明与条目列'
        卡属性={'class':'root','data-dsh-css':详情样式}
        if 可检视:
            卡属性['data-inspect']=''
        if 材料.说明 is not None:
            卡属性['data-caption']=''
        子=[]
        if 材料.说明 is not None:
            子.append(div({'data-dsh-css':详情样式,'class':'caption'},材料.说明))
        子.extend(自身.计算条目列(材料,打开文件))
        if 材料.未变 is not None:
            子.append(自身.计算未变列(材料,打开文件))
        super().__init__(卡属性,*子)

    @staticmethod
    def 状态字形(条目:详情项)->object:
        '增减号优先于状态字形'
        if 条目.变更值==变更新增:
            return 加号
        if 条目.变更值==变更移除:
            return 减号
        if 条目.状态 is not None and 条目.状态.状态值==已完成值:
            return icons.具名图标.勾16({'size':14})
        if 条目.状态 is not None and 条目.状态.状态值==进行中值:
            return icons.具名图标.播放16({'size':14})
        return span({'data-dsh-css':详情样式,'class':'pending'})

    @staticmethod
    def 状态读名(条目:详情项)->str:
        '变更标签优先，其次状态自己的标签'
        if 条目.变更标签 is not None:
            return 条目.变更标签
        if 条目.状态 is not None:
            return 条目.状态.标签
        return ''

    @staticmethod
    def 计算状态文(条目:详情项)->list:
        '上一状态、箭头与当前状态文'
        子=[]
        if 条目.上一状态 is not None:
            子.append(span({'data-dsh-css':详情样式,'class':'previous'},条目.上一状态))
            子.append(状态分隔)
        if 条目.状态 is not None:
            子.append(span({},条目.状态.标签))
        if (条目.变更值==变更更新 and 条目.上一状态 is None
                and 条目.变更标签 is not None):
            子.append(变更分隔+条目.变更标签)
        return 子

    @staticmethod
    def 计算打开回调(位置:详情位置,打开:可调用)->可调用:
        '点击路径时打开文件。行号缺席时打开整份文件'

        def 点击_路径(事件:object=None):
            '整个回调只转发一次打开动作'
            if 位置.行号 is None:
                打开(位置.路径)
                return
            打开(位置.路径,{'line':位置.行号})
        return 点击_路径

    @classmethod
    def 计算标题行(类,条目:详情项,打开文件:可调用|None)->object:
        '图标位、可点标题、徽章与状态文'
        头子=[]
        if 条目.状态 is not None:
            头子.append(span({
                'class':'status',
                'data-dsh-css':详情样式,
                'role':'img',
                'aria-label':类.状态读名(条目),
            },类.状态字形(条目)))
        if 条目.位置 is not None and 打开文件 is not None:
            头子.append(button({
                'data-dsh-css':详情样式,
                'class':'path',
                'type':'button',
                '被点击时':类.计算打开回调(条目.位置,打开文件),
            },条目.标题))
        else:
            头子.append(span({'data-dsh-css':详情样式,'class':'text'},条目.标题))
        if 条目.徽章 is not None:
            徽章属性={'class':'badge','data-dsh-css':详情样式}
            if 条目.徽章.色调 is not None:
                徽章属性['data-tone']=条目.徽章.色调
            头子.append(span(徽章属性,条目.徽章.标签))
        if 条目.状态 is not None:
            头子.append(span({'data-dsh-css':详情样式,'class':'statusText'},
                *类.计算状态文(条目)))
        return div({'data-dsh-css':详情样式,'class':'heading'},*头子)

    @staticmethod
    def 计算字段表(条目:详情项)->list:
        '有字段才出字段表'
        if len(条目.字段列)==0:
            return []
        子=[]
        for 字段 in 条目.字段列:
            子.append(div(
                {'class':'field','data-dsh-css':详情样式},
                dt({},字段.标签),
                dd({},字段.值文本),
            ))
        return [dl({'class':'fields','data-dsh-css':详情样式},*子)]

    @staticmethod
    def 计算行表(条目:详情项)->list:
        '纯文本行列表。None 表示没有这一项，空元组仍画空列表'
        if 条目.行文列 is None:
            return []
        子=[]
        for 行文 in 条目.行文列:
            子.append(li({},行文))
        return [ul({'class':'lines','data-dsh-css':详情样式},*子)]

    @staticmethod
    def 计算正文(条目:详情项)->list:
        'Markdown 与代码块各一段，都是纯描述'
        正文=[]
        if 条目.正文 is not None:
            正文.append(div(
                {'class':'prose','data-dsh-css':详情样式},
                div({'class':'markdown','data-dsh-css':markdown.样式_Markdown文本.样式模块},
                    *markdown.视图描述器.描述视图(markdown.定稿渲染器.定稿渲染(条目.正文))),
            ))
        if 条目.代码 is not None:
            正文.append(markdown.代码块视图(markdown.代码块规格.从份额({
                'code':条目.代码.文本,
                'lang':条目.代码.语言,
                'copyLabel':复制文字,
                'class':'code',
            })))
        return 正文

    @staticmethod
    def 计算折叠组(类名:str,标签:str,标签包行内:bool,条目节点:list)->object:
        '可折叠分组。摘要带展开箭头，正文是一列条目'
        标签子=span({},标签) if 标签包行内 else 标签
        return details(
            {'class':类名,'data-dsh-css':详情样式},
            summary({},icons.具名图标.右chevron14({}),标签子),
            ul({'class':'list','data-dsh-css':详情样式},*条目节点),
        )

    @classmethod
    def 计算分组(类,条目:详情项,打开文件:可调用|None)->list:
        '每个分组是一张可折叠的条目列表'
        if len(条目.分组列)==0:
            return []
        组节点=[]
        for 组 in 条目.分组列:
            子=[]
            for 子条目 in 组.条目列:
                子.append(类.计算条目(子条目,打开文件))
            组节点.append(类.计算折叠组(分组类名,组.标签,True,子))
        return 组节点

    @classmethod
    def 计算条目(类,条目:详情项,打开文件:可调用|None)->object:
        '一条记录、回执或分组项'
        子=[]
        if 条目.标题 is not None:
            子.append(类.计算标题行(条目,打开文件))
        if 条目.副标题 is not None:
            子.append(div({'data-dsh-css':详情样式,'class':'subtitle'},条目.副标题))
        if 条目.描述 is not None:
            子.append(p({'data-dsh-css':详情样式,'class':'description'},条目.描述))
        子.extend(类.计算字段表(条目))
        子.extend(类.计算行表(条目))
        子.extend(类.计算正文(条目))
        子.extend(类.计算分组(条目,打开文件))
        项属性={'class':'item','data-dsh-css':详情样式}
        if 条目.变更值 is not None:
            项属性['data-change']=条目.变更值
        return li(项属性,*子)

    @classmethod
    def 计算条目列(类,材料:详情卡,打开文件:可调用|None)->list:
        '空列表换成一句空态说明'
        if len(材料.条目列)==0:
            说明=材料.空态 if 材料.空态 is not None else 空态说明
            return [p({'data-dsh-css':详情样式,'class':'empty'},说明)]
        节点=[]
        for 条目 in 材料.条目列:
            节点.append(类.计算条目(条目,打开文件))
        return [ul({'data-dsh-css':详情样式,'class':'list'},*节点)]

    @classmethod
    def 计算未变列(类,材料:详情卡,打开文件:可调用|None)->object:
        '未变化的那一份收进一个折叠组'
        节点=[]
        for 条目 in 材料.未变.条目列:
            节点.append(类.计算条目(条目,打开文件))
        return 类.计算折叠组(未变类名,材料.未变.标签,False,节点)
