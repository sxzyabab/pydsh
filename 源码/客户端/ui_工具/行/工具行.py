'工具行。一个行组件吃所有工具，展开体自己认卡件，工具差异只在表里'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import replace as 替换
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from pywebbridge.元素 import a,button,div,span
lazy from ...ui_基础界面组件 import icons,原语控件
lazy from ...ui_基础界面组件 import 组件
lazy from ..模型.差异 import 差异读取
lazy from ..模型.读取 import 读取解析
lazy from ..模型.检索 import 检索解析
lazy from ..模型.网页 import 网页解析
lazy from ..模型.图像 import 图像解析
lazy from ..模型.详情卡片 import 详情卡片解析
lazy from ..模型.终端 import 终端读取
lazy from ..模型.工具行材料 import (
    行状态,行变体,网页抓取失败,工具行材料读取,
)
lazy from ..模型.工具块 import 工具块读取
lazy from ..模型.自动拒绝 import 自动拒绝工具
lazy from .卡片 import 退出码角标,问答所有样式,详情正文类名,详情所有样式,角标所有样式
lazy from .展开体 import (
    提问体,终端体,差异体,读取体,图像体,检索体,网页体,详情体,代码体,
    输入输出体,差异合计,
)
lazy from .样式_工具行 import 样式模块,所有样式 as 工具行样式表
if 仅类型检查:
    from ..模型.工具行材料 import 工具行材料
    from ..模型.终端 import 终端卡片
    from ..模型.详情形状 import 详情卡
    from .展开体 import 展开体,差异合计

__all__=['工具行','展开状态','状态读屏','样式模块','所有样式','聊天变了']

#变体到前导图标。全部按 14 画在 16 的格子里
变体图标=frozendict({
    行变体.搜索:icons.具名图标.检索16,
    行变体.读取:icons.具名图标.浏览16,
    行变体.命令:icons.具名图标.接口14,
    行变体.写入:icons.具名图标.编辑16,
    行变体.编辑:icons.具名图标.编辑16,
    行变体.代码:icons.具名图标.代码16,
    行变体.其他:icons.具名图标.星闪16,
})

#状态到读屏文字。成功态没有可念的
状态读屏=frozendict({
    行状态.准备中:'正在准备调用',
    行状态.运行中:'运行中',
    行状态.失败:'失败',
    行状态.已停止:'已停止',
})

#工具行读的调用块来自对话快照。快照换了这一行就换自己
聊天变了='conversation/session-changed'

#语言服务的操作到标题。键是参数的 operation 原文
语言服务标题=frozendict({
    'goToDefinition':'查找定义',
    'findReferences':'查找引用',
    'goToImplementation':'查找实现',
    'hover':'查看符号信息',
})

子智能体工具=('subagent','subagent_fork')
语言服务工具名='lsp'
网页获取工具名='web_fetch'
等待智能体工具名='wait_agent'
视图槽子键='体'
查看按钮文字='查看'
文件分隔='，'
移动箭头=' → '


class 展开状态:
    '一行的展开开合。组件自己持有，切换只改这里'
    def __init__(自身):
        '默认收起'
        自身.打开=False


class 工具行(组件):
    '''一行工具摘要与可选展开体。

    行内画的三张无状态卡（退出角标、提问记录、详情）是纯描述；
    终端、差异、读取、检索、网页这五张有自己状态的卡由渲染器建根。'''
    __样式表__=(
        *工具行样式表,*原语控件.状态与动效.文字闪烁所有样式,
        *角标所有样式,*问答所有样式,*详情所有样式)
    必需份额=('block','toolName')
    __监听事件__=(聊天变了,)#调用块来自对话快照，快照换了这一行就换自己

    def __init__(自身,属性:dict|None=None,**关键字参数:object):
        '只记份额与本行的展开状态。材料每轮由 子组件 先算一次，渲染只读它'
        合并=dict(属性 if 属性 is not None else {})
        合并.update(关键字参数)
        super().__init__(合并)
        自身.展开状态=展开状态()
        自身.材料=None
        自身.详情=None
        自身.提问卡=None
        自身.展开=None
        自身.退出角标=None

    ################################ 挂钩 ################################

    def 取详情(自身,块:dict)->详情卡|None:
        '详情类工具的卡片。待办行覆盖这里换成差异卡'
        return 详情卡片解析.解析(块)

    def 取提问卡(自身)->dict|None:
        '提问记录卡。提问行覆盖这里，普通工具没有'
        return None

    ################################ 材料 ################################

    def 读材料(自身)->工具行材料:
        '把这一轮份额读成只读材料。子类在这里加订阅数据'
        属性=自身.属性
        return 工具行材料读取.读取(
            属性['toolName'],属性['block'],属性.get('cwd'),属性.get('home'))

    def 算材料(自身):
        '每轮重读材料。详情、提问卡、退出角标与展开体都在这一步定'
        块=自身.属性['block']
        终端=终端读取.解析终端卡片(块,自身.属性.get('cwd'))
        材料=自身.读材料()
        #退出码非零是结果数据，调用本身仍算成功，所以行状态在这里补成失败
        if 终端 is not None and 材料.状态 is 行状态.成功 and 终端.是失败():
            材料=替换(材料,状态=行状态.失败)
        自身.材料=自身.细化材料(材料,块)
        自身.退出角标=终端.计算退出文字() if 终端 is not None else None
        自身.展开=自身.计算展开体(终端)

    def 细化材料(自身,材料:工具行材料,块:dict)->工具行材料:
        '''把自动拒绝、语言服务标题、获取失败码与详情摘要压进材料。

        自动拒绝换掉输出与摘要，并且不再露参数正文 —— 被拒的调用没有发生过。'''
        材料=自身.补拒绝(材料)
        材料=自身.改标题(材料,块)
        材料=自身.补网页失败(材料,块)
        自身.详情=自身.取详情(块)
        自身.提问卡=自身.取提问卡()
        return 自身.补详情摘要(材料)

    def 补拒绝(自身,材料:工具行材料)->工具行材料:
        '被自动审查拒绝时换掉摘要与输出'
        if 材料.拒绝原因 is None:
            return 材料
        文案=自动拒绝工具.本地化(材料.拒绝原因)
        return 替换(
            材料,摘要=文案.摘要,错误摘要=文案.摘要,输出=文案.输出,输入原文=None)

    def 改标题(自身,材料:工具行材料,块:dict)->工具行材料:
        '语言服务按操作换标题，子智能体按任务描述换摘要'
        工具名=自身.属性['toolName']
        if 工具名==语言服务工具名:
            已解析=工具块读取.解析调用(块)
            if 已解析 is None:
                return 材料
            操作=已解析.参数.get('operation')
            if type(操作) is str and 操作 in 语言服务标题:
                return 替换(材料,标题=语言服务标题[操作])
            return 材料
        if 工具名 not in 子智能体工具:
            return 材料
        任务=自身.读任务摘要(块)
        return 材料 if 任务 is None else 替换(材料,摘要=任务)

    def 读任务摘要(自身,块:dict)->str|None:
        '子智能体行的摘要取流式 description，旧记录退回 prompt 首行'
        for 键 in ('description','prompt'):
            文本=块['args'].文本(键)
            if 文本 is None:
                continue
            行=文本.lstrip()
            if 行!='':
                return 行.split('\n')[0]
        return None

    def 补网页失败(自身,材料:工具行材料,块:dict)->工具行材料:
        '获取的传输失败码在收起行上换成一句人话，展开后的输出仍留原始码'
        if 材料.状态 is not 行状态.失败:
            return 材料
        if 自身.属性['toolName']!=网页获取工具名:
            return 材料
        错误=块.get('error')
        码=错误.get('code') if type(错误) is dict else None
        if 码 not in 网页抓取失败:
            return 材料
        return 替换(材料,错误摘要=网页抓取失败[码])

    def 补详情摘要(自身,材料:工具行材料)->工具行材料:
        '详情类工具用它的摘要、第一条标题或空态替换通用摘要'
        详情=自身.详情
        if 详情 is None:
            return 材料
        摘要=详情.摘要
        if 摘要 is None and len(详情.条目列)>0:
            摘要=详情.条目列[0].标题
        if 摘要 is None:
            摘要=详情.空态
        if 摘要 is None:
            return 材料
        if 自身.属性['toolName']==等待智能体工具名:
            return 替换(材料,摘要='',标题=摘要)
        return 替换(材料,摘要=摘要)

    ################################ 展开体 ################################

    def 计算展开体(自身,终端:终端卡片|None)->展开体|None:
        '按这一轮的材料挑一张卡。卡片材料与输入输出互斥，先到的赢'
        块=自身.属性['block']
        if 自身.提问卡 is not None:
            return 提问体(提问卡材料=自身.提问卡)
        if 终端 is not None:
            return 终端体(卡片=终端)
        卡=差异读取.解析差异卡(块)
        if 卡 is not None:
            return 差异体(差异卡=卡)
        卡=读取解析.解析读取卡片(块,自身.属性.get('cwd'),自身.属性.get('home'))
        if 卡 is not None:
            return 读取体(读取卡片=卡)
        卡=图像解析.解析图像材料(块)
        渲染槽=自身.属性.get('renderSlot')
        if 卡 is not None and 渲染槽 is not None:
            return 图像体(图像材料=卡,渲染槽=渲染槽,载图=自身.属性.get('loadImage'))
        卡=检索解析.解析检索材料(块)
        if 卡 is not None:
            return 检索体(检索材料=卡)
        卡=网页解析.解析网页材料(块)
        if 卡 is not None:
            return 网页体(网页材料=卡)
        if 自身.详情 is not None:
            return 详情体(
                材料=自身.详情,
                可检视=自身.属性.get('inspect') is not None,
                打开文件=自身.属性.get('onOpenFile'),
            )
        return 自身.计算文字体()

    def 计算文字体(自身)->展开体|None:
        '没有结构化卡片时，退回参数正文与结果文本'
        体文=自身.输入文本()
        if 体文 is not None and 自身.材料.变体 is 行变体.代码:
            return 代码体(代码=体文)
        if 体文 is None and 自身.材料.输出 is None:
            return None
        return 输入输出体(
            输入=体文,
            输出=自身.材料.输出,
            失败=自身.材料.状态 is 行状态.失败,
        )

    def 输入文本(自身)->str|None:
        '单文件工具不给参数正文，路径链接就是它唯一的参数交互'
        if 自身.材料.文件路径 is not None:
            return None
        return 工具行材料读取.格式化输入(自身.材料.变体,自身.材料.输入原文)

    def 可展开(自身)->bool:
        '准备中不展开。有卡片、有输入或有输出就可展开'
        材料=自身.材料
        return 材料.状态 is not 行状态.准备中 and (
            材料.输入原文 is not None or 材料.输出 is not None or 自身.展开 is not None)

    ################################ 描述 ################################

    def 渲染(自身)->object:
        '根带这一行的变体、工具名与状态。摘要行之后是展开体'
        材料=自身.材料
        子=[]
        提示=状态读屏.get(材料.状态)
        if 提示 is not None:
            子.append(span({'data-dsh-css':样式模块,'class':'visuallyHidden'},提示))
        子.append(自身.计算摘要行(材料))
        if 自身.展开状态.打开 and 自身.可展开() and 自身.展开 is not None:
            子.append(自身.计算展开体描述(自身.展开))
        return div({
            'data-dsh-css':样式模块,
            'class':'root',
            'data-variant':材料.变体,
            'data-state':材料.状态,
            'data-tool':自身.属性['toolName'],
        },*子)

    def 子组件(自身)->tuple:
        '先算这一轮材料，再声明那五张由渲染器建根的卡'
        自身.算材料()
        展开=自身.展开
        if 展开 is None or 展开.卡件 is None or not 自身.可展开():
            return ()
        return ((视图槽子键,展开.卡件,展开.计算份额()),)

    def 计算摘要行(自身,材料:工具行材料)->object:
        '前导图标、标题、摘要、退出角标、后缀与增减合计'
        #前导和标题，摘要非空才加分隔
        行子=[自身.计算前导(材料),
            原语控件.状态与动效.闪烁文字(材料.标题,自身.运行中(材料),'title')]
        if 材料.摘要!='':
            行子.append(span({
                'data-dsh-css':样式模块,
                'class':'sep',
                'data-shimmer-decoration':'',
                'aria-hidden':'true',
            }))
            行子.append(自身.计算摘要节点(材料))
            if 自身.退出角标 is not None:
                行子.append(退出码角标.造(自身.退出角标))
            if 材料.摘要后缀 is not None:
                行子.append(span({'data-dsh-css':样式模块,'class':'summarySuffix'},
                    材料.摘要后缀))
            合计=自身.差异行数()
            if 合计 is not None:
                行子.append(span(
                    {'data-dsh-css':样式模块,'class':'summarySuffix diffStat'},
                    span({'data-dsh-css':样式模块,'class':'diffAdded'},'+'+str(合计.增加行数)),
                    ' ',
                    span({'data-dsh-css':样式模块,'class':'diffRemoved'},'-'+str(合计.删除行数)),
                ))
        for 动作 in 自身.计算行尾(材料):
            行子.append(动作)
        可展开=自身.可展开()
        属性={
            'data-dsh-css':样式模块,'class':'row',
            'data-expandable':'' if 可展开 else None,
            'role':'button' if 可展开 else None,
            'tabindex':'0' if 可展开 else None,
            'aria-expanded':('true' if 自身.展开状态.打开 else 'false') if 可展开 else None,
            '被点击时':自身.点击_行 if 可展开 else None,
            '键按下时':自身.键行 if 可展开 else None,
        }
        return div(属性,*行子)

    def 计算行尾(自身,材料:工具行材料)->tuple:
        '摘要之后、整行点击区里的额外动作。普通行没有'
        return ()

    def 运行中(自身,材料:工具行材料)->bool:
        '运行与准备中才扫光'
        return 材料.状态 is 行状态.运行中 or 材料.状态 is 行状态.准备中

    def 差异行数(自身)->差异合计|None:
        '成功行尾部的增删合计。展开体是差异时才有'
        if 自身.材料.状态 in (行状态.失败,行状态.已停止):
            return None
        if not 自身.展开.算差异行数:
            return None
        return 差异合计.计算(自身.展开.差异卡.差异列)

    def 计算前导(自身,材料:工具行材料)->object:
        '图标格子。没有图标也留一格'
        return span({'data-dsh-css':样式模块,'class':'leading'},
            变体图标[材料.变体]({'size':14}))

    def 计算摘要节点(自身,材料:工具行材料)->object:
        '多文件补丁逐个链接，单文件整段是按钮，有外链是锚，否则截断文字'
        打开文件=自身.属性.get('onOpenFile')
        if 材料.文件目标列 is not None and 打开文件 is not None:
            if 材料.状态 is 行状态.成功:
                return 自身.计算文件目标串(材料.文件目标列)
        if 材料.文件路径 is not None and 打开文件 is not None:
            return button({
                'data-dsh-css':样式模块,
                'class':'fileLink',
                'type':'button',
                '被点击时':自身.计算打开文件回调(
                    材料.文件路径,读取解析.解析读取调用行(自身.属性['block'])),
                '键按下时':自身.键停,
            },材料.摘要)
        链接=网页解析.网页获取链接(自身.属性['block'])
        if 链接 is not None and 材料.状态 is 行状态.成功:
            return a({
                'data-dsh-css':样式模块,
                'class':'fileLink',
                'href':链接,
                'target':'_blank',
                'rel':'noopener noreferrer',
                '被点击时':自身.停链接,
                '键按下时':自身.键停,
            },材料.摘要)
        return 自身.计算纯摘要(材料)

    def 计算文件目标串(自身,目标列:tuple)->object:
        '一行里排开每个文件，移动读 来源 → 目标'
        子=[]
        for 序号,目标 in enumerate(目标列):
            if 序号>0:
                子.append(文件分隔)
            if 目标.来源 is not None:
                子.append(目标.来源+移动箭头)
            if 目标.文件路径 is None:
                子.append(目标.标签)
            else:
                子.append(button({
                    'data-dsh-css':样式模块,
                    'class':'fileLink',
                    'type':'button',
                    '被点击时':自身.计算打开文件回调(目标.文件路径,None),
                    '键按下时':自身.键停,
                },目标.标签))
        return span({'data-dsh-css':样式模块,'class':'fileLinks'},*子)

    def 计算纯摘要(自身,材料:工具行材料)->object:
        '截断文字。失败与停止各有配色，有退出角标的走中立色'
        类名='summary'
        if 自身.退出角标 is None and 材料.状态 is 行状态.失败:
            类名=类名+' errorSummary'
        if 自身.退出角标 is None and 材料.状态 is 行状态.已停止:
            类名=类名+' stoppedSummary'
        return span({'data-dsh-css':样式模块,'class':类名},材料.摘要)

    def 计算展开体描述(自身,展开:展开体)->object:
        '卡件的坑、行内描述与查看按钮'
        子=list(展开.计算描述(自身))
        查看=自身.属性.get('inspect')
        if 查看 is not None:
            子.append(button({
                'data-dsh-css':样式模块,
                'class':'inspectButton',
                'type':'button',
                '被点击时':自身.计算查看回调(查看),
            },icons.具名图标.检视12({}),查看按钮文字))
        类名='bodyWrap'
        if 展开.是详情卡:
            类名=类名+' '+详情正文类名
        return div({'data-dsh-css':样式模块,'class':类名},*子)

    ################################ 回调 ################################

    def 点击_行(自身,事件:object=None):
        '整行切换展开'
        if not 自身.可展开():
            return
        自身.展开状态.打开=not 自身.展开状态.打开
        自身.刷新()

    def 键行(自身,事件:object):
        '回车和空格切换展开，并挡掉页面滚动'
        键=事件.key
        if 键!='Enter' and 键!=' ':
            return
        事件.preventDefault()
        自身.点击_行()

    def 停链接(自身,事件:object):
        '链接点击不切换展开'
        事件.stopPropagation()

    def 键停(自身,事件:object):
        '回车和空格留在链接上，不冒泡去切换行'
        键=事件.key
        if 键=='Enter' or 键==' ':
            事件.stopPropagation()

    def 计算打开文件回调(自身,路径:str,行号:int|None)->可调用:
        '点路径打开文件。行号缺席时打开整份文件'
        打开=自身.属性['onOpenFile']

        def 点击_文件项(事件:object):
            '整行不因此展开'
            事件.stopPropagation()
            if 行号 is None:
                打开(路径)
                return
            打开(路径,{'line':行号})
        return 点击_文件项

    def 计算查看回调(自身,查看:可调用)->可调用:
        '打开轨迹里的这次调用'

        def 点击_查看按钮(事件:object=None):
            '回调读活份额'
            查看()
        return 点击_查看按钮
