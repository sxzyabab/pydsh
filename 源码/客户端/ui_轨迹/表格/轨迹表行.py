'账本里的两列：事件栏与内容栏，以及一行的身份与标记'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from pywebbridge.元素 import button,div,span,td,tr,元素
lazy from ..支撑.轨迹记录 import 运行态,账本种类名,账本种类类,账本格,账本记录
lazy from .虚拟行 import 虚拟行编组#行身份
lazy from .轨迹表工具 import 记录说明,工具部件
lazy from .轨迹表详情 import 账本态
lazy from .样式_轨迹表 import 样式模块

__all__=['事件栏','请求边界按钮','收起摘要','内容正文','账本行','账本行构造']


class 事件栏(div):
    '事件列的内容区：种类胶囊靠右摆放'
    def __init__(自身,种类:str):
        super().__init__({'class':'eventInner','data-dsh-css':样式模块},
            span({'class':'kindSlot','data-dsh-css':样式模块},
                span({
                    'class':'kindTag '+(账本种类类.get(种类) or 种类 or ''),
                    'data-dsh-css':样式模块,
                    'data-role-kind':种类 or '',
                },span({'class':'kindTagLabel','data-dsh-css':样式模块},账本种类名.get(种类,'')))))


class 请求边界按钮(button):
    '请求边界的圆点按钮，偏移量决定叠放位置'
    def __init__(自身,标签:str,偏移:str,按下:可调用):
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
    def __init__(自身,摘要:str):
        super().__init__({'class':'collapsedTurnContent','data-dsh-css':样式模块,'title':摘要},
            span({'class':'collapsedTurnEllipsis','data-dsh-css':样式模块},'…'),
            span({'class':'collapsedTurnText','data-dsh-css':样式模块},摘要))


class 内容正文(元素):
    '内容列里的一段正文。有结果时箭头后面跟结果'
    def __init__(自身,列表文字:str,结果:str|None=None,是错误:bool=False):
        '只记这一格的参数，有没有结果决定结构'
        自身.列表文字=列表文字
        自身.结果=结果
        自身.是错误=是错误
        super().__init__({})

    def 构建(自身)->object:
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
    def __init__(自身,行属性:dict,事件子:list,内容子:list):
        super().__init__(行属性,
            td({'class':'event','data-dsh-css':样式模块},*事件子),
            td({'class':'content','data-dsh-css':样式模块},*内容子),
        )


class 账本行构造:
    '一条账本行：身份、标记与两列内容都按这一轮的快照算'
    @staticmethod
    def 列表文字(格:账本格,部件:工具部件|None)->str:
        '内容列那一段文字。仅工具调用单独一句'
        if 格.是否仅工具调用():
            return '（仅工具调用）'
        if 部件 is None:
            return 记录说明.展示(格)
        if 部件.参数 is None:
            return 部件.名称
        return 部件.名称+' '+部件.参数

    @staticmethod
    def 行标记(记录:账本记录,选中:账本记录|None,焦点:object)->dict:
        '收起、错误、选中与焦点写进行属性。条件属性缺席即 None，DOM 属性是白名单 dict'
        格=记录.格
        收起=记录.已收起
        选中这行=not 收起 and 选中 is not None and 选中.格.序号==格.序号
        return {
            'data-kind':格.种类 or '',
            'data-trajectory-row-key':虚拟行编组.记录键(记录),
            'data-record-index':None if 收起 or 格.只请求 else str(格.序号),
            'data-request-only':'true' if 格.只请求 else None,
            'data-group-start':'true' if 记录.组首 else None,
            'data-turn-start':'true' if 记录.轮首 else None,
            'data-error':'true' if 格.出错 else None,
            'data-running':'true' if 格.状态()==运行态.等待 else None,
            'data-turn-end':'true' if 记录.轮末 else None,
            'data-collapsed-summary':记录.折叠种类,
            'data-selected':'true' if 选中这行 else None,
            'aria-selected':'true' if 选中这行 else None,
            'data-timeline-focus':None if 收起 or 焦点 is None else ('inside' if 格.序号 in 焦点 else 'outside'),
        }

    @staticmethod
    def 无障碍标签(记录:账本记录,请求号:object,列表文字:str)->str:
        '这一行读屏时念的那一句'
        格=记录.格
        if 记录.已收起:
            种类字='轮次' if 记录.折叠种类=='turn' else '助手'
            return '已收起的'+种类字+'概述，'+(记录.折叠摘要 or '')
        if 格.只请求:
            return '请求 '+str(请求号 or '')+'，压缩'
        前缀='' if 请求号 is None else '请求 '+str(请求号)+'，'
        return 前缀+账本种类名.get(格.种类,'')+'，'+(列表文字 or '无内容')

    @staticmethod
    def 新建(记录:账本记录,边界:dict,编号:dict,游程:dict,属性:dict,选中:账本记录|None,态:账本态,刷新:可调用)->账本行:
        '一条账本行：身份、标记与两列内容都按这一轮的快照算'
        格=记录.格
        收起=记录.已收起
        请求号=None
        收起轮次=属性.get('collapsedTurns') or set()
        if 边界.get(记录.组键)==格.序号 and not 收起 and (记录.回合 is None or 记录.回合 not in 收起轮次):
            请求号=编号.get(记录.组键)
        部件=记录说明.拆部件(格,记录说明.展示(格))
        结果=记录说明.结果(格)
        列表文字=账本行构造.列表文字(格,部件)

        #先算这一行能不能点，再按它装事件列
        单个工具=(
            格.种类=='context' and len(格.源块)==1
            and 格.源块[0].种类 in ('tool-addition','tool-removal')
        )
        可交互=not 格.只请求 and not 单个工具
        行属性=账本行构造.行标记(记录,选中,属性.get('timelineFocusIndexes'))
        行属性['aria-label']=账本行构造.无障碍标签(记录,请求号,列表文字)
        if 可交互:
            行属性['tabIndex']=0
            行属性['被点击时']=账本行构造.点击处理(记录,属性,态,刷新)
        事件子=账本行构造.事件列(记录,请求号,游程,属性,态,刷新)
        内容子=[]
        if not 格.只请求:
            if 收起:
                内容子.append(收起摘要(记录.折叠摘要 or ''))
            else:
                内容子.append(内容正文(列表文字,结果,格.出错))
        return 账本行(行属性,事件子,内容子)

    @staticmethod
    def 点击处理(记录:账本记录,属性:dict,态:账本态,刷新:可调用)->可调用:
        '选中记录，或展开收起的摘要'
        def 点击_表格行(事件:object=None):
            '行被点中'
            if 记录.已收起:
                回合=记录.回合
                if 记录.折叠种类=='turn' and 回合 is not None and callable(属性.get('onToggleTurn')):
                    属性['onToggleTurn'](回合)
                elif callable(属性.get('onToggleAssistant')):
                    属性['onToggleAssistant'](记录.格.记录身份())
                return
            态.打开记录(记录)
            if callable(属性.get('onRecordSelect')):
                属性['onRecordSelect'](记录.格.序号)
            刷新()
        return 点击_表格行

    @staticmethod
    def 事件列(记录:账本记录,请求号:object,游程:dict,属性:dict,态:账本态,刷新:可调用)->list:
        '事件列：可选的请求边界钮与种类胶囊'
        事件子=[]
        if 请求号 is not None:
            编号列=属性.get('requestNumbers') or ()
            是压缩=any(项.编号==请求号 and 项.是否压缩 for 项 in 编号列)
            标签='请求 #'+str(请求号)+(' · 压缩' if 是压缩 else '')
            偏移=str((游程.get(记录.格.序号) or 0)*8)+'px'
            事件子.append(请求边界按钮(
                标签,偏移,账本行构造.开请求处理(请求号,属性,态,刷新),
            ))
        if not 记录.已收起 and not 记录.格.只请求:
            事件子.append(事件栏(记录.格.种类 or ''))
        return 事件子

    @staticmethod
    def 开请求处理(请求号:object,属性:dict,态:账本态,刷新:可调用)->可调用:
        '打开请求检查器'
        def 开请求(事件:object):
            '边界钮被点中'
            事件.stopPropagation()
            for 项 in 属性.get('requestNumbers') or ():
                if 项.编号==请求号:
                    态.打开请求(项)
                    刷新()
                    return
        return 开请求
