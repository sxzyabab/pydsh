'待办行。计划更新一行，取消的调用不显示成已完成'
from __future__ import annotations
lazy from dataclasses import replace as 替换
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ..模型.待办差异 import 待办差异解析
lazy from ..模型.工具块 import 工具块读取
lazy from .工具行 import 工具行
if 仅类型检查:
    from ..模型.工具行材料 import 工具行材料
    from ..模型.详情形状 import 详情卡

__all__=['待办行']

对话变了='conversation/session-changed'#对话绑定换快照时广播
会话视图变了='session/view-invalidated'#界面会话广播
已完成后缀=' 已完成'
进行中分隔=' · '
并行前缀='+'
后缀分隔=' · '
完成态='completed'
进行态='in_progress'


class 待办行(工具行):
    '计划更新一行。订阅待办历史，与上一次清单比较出增删改'
    必需份额=('block','toolName','待办历史','会话')
    __监听事件__=(对话变了,会话视图变了)#待办历史与更早判断都从这两份快照读

    def __init__(自身,属性:dict|None=None,**关键字参数:object):
        '差异先置空，首轮材料里由 取详情 填'
        自身.本轮差异=None
        合并=dict(属性 if 属性 is not None else {})
        合并.update(关键字参数)
        super().__init__(合并)

    def 取详情(自身,块:dict)->详情卡|None:
        '待办卡换成与上一次清单的差异。返回详情卡让它走详情展开体'
        属性=自身.属性
        调用标识=块['callId']
        历史=None
        快照=属性['待办历史'].取快照()
        if type(快照) is dict and 调用标识 in 快照:
            历史=快照[调用标识]
        还有更早=属性['会话'].读快照().还有更早 is True
        自身.本轮差异=待办差异解析.解析(块,历史,还有更早)
        return None if 自身.本轮差异 is None else 自身.本轮差异.详情

    def 细化材料(自身,材料:工具行材料,块:dict)->工具行材料:
        '先让通用行压详情摘要，再补上差异摘要与并行计数'
        材料=super().细化材料(材料,块)
        差异=自身.本轮差异
        汇总数=自身.计算汇总(材料.输入原文)
        if 汇总数 is not None:
            材料=替换(材料,摘要=汇总数[0])
        后缀段=[]
        if 差异 is not None and 差异.摘要!='':
            后缀段.append(差异.摘要)
        if 汇总数 is not None and 汇总数[1]>0:
            后缀段.append(并行前缀+str(汇总数[1]))
        if len(后缀段)==0:
            return 材料
        return 替换(材料,摘要后缀=后缀分隔.join(后缀段))

    @staticmethod
    def 计算汇总(参数原文:object)->tuple|None:
        '从 todo_write 参数汇总完成数与进行中的第一条。参数认不出则 None'
        已解析=工具块读取.解析JSON(参数原文)
        if type(已解析) is not dict:
            return None
        待办=已解析.get('todos')
        if type(待办) is not list:
            return None
        for 项 in 待办:
            if type(项) is not dict:
                return None
        完成数=0
        进行中=[]
        for 项 in 待办:
            状态=项.get('status')
            if 状态==完成态:
                完成数=完成数+1
            elif 状态==进行态:
                内容=项.get('content')
                if type(内容) is str and 内容.strip()!='':
                    进行中.append(内容)
        头=str(完成数)+'/'+str(len(待办))+已完成后缀
        if len(进行中)==0:
            return 头,0
        return 头+进行中分隔+进行中[0],len(进行中)-1
