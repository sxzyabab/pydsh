'账本里的两列：事件栏与内容栏，以及一行的身份与标记'
from pywebbridge.元素 import button,div,span,td,tr,元素
from ..支撑.轨迹记录 import 轨迹记录身份
from .虚拟行 import 轨迹虚拟记录键#行身份
from .轨迹表工具 import 仅工具调用,记录展示说明,记录结果说明,记录状态,工具说明部件,种类名,种类类,请求键#行内容
from .样式_轨迹表 import 样式模块

__all__=['事件栏','请求边界钮','收起摘要','内容正文','账本行','新建账本行']


class 事件栏(div):
    '事件列的内容区：种类胶囊靠右摆放'
    def __init__(自身,种类):
        super().__init__({'class':'eventInner','data-dsh-css':样式模块},
            span({'class':'kindSlot','data-dsh-css':样式模块},
                span({
                    'class':'kindTag '+种类类.get(种类,种类 or ''),
                    'data-dsh-css':样式模块,
                    'data-role-kind':种类 or '',
                },span({'class':'kindTagLabel','data-dsh-css':样式模块},种类名.get(种类,'')))))


class 请求边界钮(button):
    '请求边界的圆点按钮，偏移量决定叠放位置'
    def __init__(自身,标签,偏移,按下):
        super().__init__({
            'type':'button',
            'class':'requestBoundaryControl',
            'data-dsh-css':样式模块,
            'aria-label':标签,
            'data-label':标签,
            '被点击时':按下,
        },样式={'--request-boundary-offset':偏移})


class 收起摘要(span):
    '收起的轮次或助手概述，悬停显示全文'
    def __init__(自身,摘要):
        super().__init__({'class':'collapsedTurnContent','data-dsh-css':样式模块,'title':摘要},
            span({'class':'collapsedTurnEllipsis','data-dsh-css':样式模块},'…'),
            span({'class':'collapsedTurnText','data-dsh-css':样式模块},摘要))


class 内容正文(元素):
    '内容列里的一段正文。有结果时箭头后面跟结果'
    def __init__(自身,列表文字,结果=None,是错误=False):
        '只记这一格的参数，有没有结果决定结构'
        自身.列表文字=列表文字
        自身.结果=结果
        自身.是错误=是错误
        super().__init__({})

    def 构建(自身):
        '没有结果只写一行字，有结果加箭头与结果'
        列表文字=自身.列表文字
        if 自身.结果 is None:
            return span({'class':'contentText','data-dsh-css':样式模块,'title':列表文字},列表文字)
        结果=自身.结果
        return span({
            'class':'contentText',
            'data-dsh-css':样式模块,
            'title':列表文字+' → '+结果,
        },
            span({'class':'resultRequest','data-dsh-css':样式模块},列表文字),
            span({'class':'inlineResult error' if 自身.是错误 else 'inlineResult','data-dsh-css':样式模块},
                span({'class':'arrow','data-dsh-css':样式模块},'→'),
                span({
                    'class':'inlineResultText noOutputText' if 结果=='无输出' else 'inlineResultText',
                    'data-dsh-css':样式模块,
                },结果),
            ),
        )


class 账本行(tr):
    '账本里的一行：事件列与内容列'
    def __init__(自身,行属性,事件子,内容子):
        super().__init__(行属性,
            td({'class':'event','data-dsh-css':样式模块},*事件子),
            td({'class':'content','data-dsh-css':样式模块},*内容子),
        )


def 新建账本行(记录,全部,边界,编号,游程,属性,选中,态,刷新):
    '一条账本行：身份、标记与两列内容都按这一轮的快照算'
    #先从这一轮快照算出请求号和列表上的文字
    格=记录['cell']
    收起=记录.get('collapsedSummary') is not None
    仅请求=格.get('requestOnly')
    键=请求键(记录['turn'],记录['group'])
    请求号=None
    if 边界.get(键)==格.get('index') and not 收起 and (记录['turn'] is None or 记录['turn'] not in (属性.get('collapsedTurns') or set())):
        请求号=编号.get(键)
    展示=记录展示说明(格)
    结果=记录结果说明(格)
    部件=工具说明部件(格,展示)
    if 仅工具调用(格):
        列表文字='（仅工具调用）'
    elif 部件 is None:
        列表文字=展示
    else:
        列表文字=' '.join(项 for 项 in (部件.get('name'),部件.get('args')) if 项)

    #再把收起、错误、选中和焦点写进行上的标记
    行属性={'data-kind':格.get('kind') or '','data-trajectory-row-key':轨迹虚拟记录键(记录)}
    if not 收起 and not 仅请求:
        行属性['data-record-index']=str(格.get('index'))
    if 仅请求:
        行属性['data-request-only']='true'
    if 记录.get('groupStart'):
        行属性['data-group-start']='true'
    if 记录.get('turnStart'):
        行属性['data-turn-start']='true'
    if 格.get('isError'):
        行属性['data-error']='true'
    if 记录状态(记录)=='running':
        行属性['data-running']='true'
    if 记录.get('turnEnd'):
        行属性['data-turn-end']='true'
    if 记录.get('collapsedSummaryKind') is not None:
        行属性['data-collapsed-summary']=记录['collapsedSummaryKind']
    if not 收起 and 选中 is not None and 选中['cell'].get('index')==格.get('index'):
        行属性['data-selected']='true'
        行属性['aria-selected']='true'
    焦点=属性.get('timelineFocusIndexes')
    if not 收起 and 焦点 is not None:
        行属性['data-timeline-focus']='inside' if 格.get('index') in 焦点 else 'outside'
    if 收起:
        种类字='轮次' if 记录.get('collapsedSummaryKind')=='turn' else '助手'
        行属性['aria-label']='已收起的'+种类字+'概述，'+(记录.get('collapsedSummary') or '')
    elif 仅请求:
        行属性['aria-label']='请求 '+str(请求号 or '')+'，压缩'
    else:
        前缀='' if 请求号 is None else '请求 '+str(请求号)+'，'
        行属性['aria-label']=前缀+种类名.get(格.get('kind'),'')+'，'+(列表文字 or '无内容')
    单个工具=格.get('kind')=='context' and isinstance(格.get('sourceBlocks'),list) and len(格['sourceBlocks'])==1 and 格['sourceBlocks'][0].get('type') in ('tool-addition','tool-removal')
    if not 仅请求 and not 单个工具:
        行属性['tabIndex']=0

    def 点击_表格行(事件=None,记录=记录,收起=收起):
        '选中记录，或展开收起的摘要'
        if 收起:
            if 记录.get('collapsedSummaryKind')=='turn' and 记录.get('turn') is not None and callable(属性.get('onToggleTurn')):
                属性['onToggleTurn'](记录['turn'])
            elif callable(属性.get('onToggleAssistant')):
                属性['onToggleAssistant'](轨迹记录身份(记录['cell']))
            return
        态.打开记录(记录)
        if callable(属性.get('onRecordSelect')):
            属性['onRecordSelect'](记录['cell'].get('index'))
        刷新()
    #可交互的行才挂点击，并装上事件列
    if not 仅请求 and not 单个工具:
        行属性['被点击时']=点击_表格行
    事件子=[]
    if 请求号 is not None:
        标签='请求 #'+str(请求号)+(' · 压缩' if any(项.get('number')==请求号 and 项.get('purpose')=='compaction' for 项 in 属性.get('requestNumbers') or []) else '')
        def 开请求(事件,号=请求号):
            '打开请求检查器'
            事件.stopPropagation()
            for 项 in 属性.get('requestNumbers') or []:
                if 项.get('number')==号:
                    态.打开请求(项)
                    刷新()
                    return
        事件子.append(请求边界钮(标签,str((游程.get(格.get('index')) or 0)*8)+'px',开请求))
    if not 收起 and not 仅请求:
        事件子.append(事件栏(格.get('kind') or ''))

    #内容列在收起时放摘要，否则放正文
    内容子=[]
    if not 仅请求:
        if 收起:
            内容子.append(收起摘要(记录.get('collapsedSummary') or ''))
        else:
            内容子.append(内容正文(列表文字,结果,格.get('isError')))
    return 账本行(行属性,事件子,内容子)
