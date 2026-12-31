from __future__ import annotations
lazy import time as 时间模块
lazy from dataclasses import dataclass as 数据类
lazy from pywebbridge.元素 import code,details,div,span,summary,text
lazy from .....工具.线程调度 import 线程调度器#倒计时走进程内定时堆
lazy from ....ui_基础界面组件 import 状态点标记,状态点所有样式 as 状态点样式
lazy from ....ui_基础界面组件 import 闪烁文字
lazy from ....ui_基础界面组件 import 组件
lazy from ....ui_基础界面组件 import 文字闪烁所有样式 as 闪烁样式
lazy from ..视图与流程.渲染条目 import 聊天变了,会话变了,投影变了
lazy from ..样式_消息项 import 样式模块,所有样式 as 消息样式

__all__=[
    '重试节点视图','回合错误节点视图','回合满令牌节点视图','所有样式',
]

所有样式=[*消息样式,*状态点样式,*闪烁样式]
倒计时间隔毫秒=250#活动中每四分之一秒刷新一次秒数


@数据类(frozen=True)
class 重试规格:
    '一次模型重试的只读形状。node 缺席无信息，非 normal 时上限为无穷，delayMs 按零且 active 只认 True。'
    状态文:str=''
    次数:object=None
    上限:object=None
    延迟毫秒:int=0
    失败文:str=''
    活动:bool=False


class 重试规格读取:
    '重试卡的秒数、状态文字与份额归一'
    @staticmethod
    def 重试秒(毫秒:int|float)->int:
        '至少一秒'
        return max(1,-(-int(毫秒)//1000))

    @staticmethod
    def 重试状态文(节点:dict,活动:bool)->str:
        '取消、进行、已开始或已排期'
        状态=节点['retryState'] if 'retryState' in 节点 else None
        if 状态=='cancelled':
            return '模型请求重试已取消'
        if 活动:
            return '正在重试模型请求'
        if 状态=='started':
            return '已重试模型请求'
        return '等待重试模型请求'

    @staticmethod
    def 读重试规格(属性:dict)->重试规格:
        '份额只在这里读一次，渲染只读字段'
        节点=属性['node'] if 'node' in 属性 else None
        if type(节点) is not dict:
            节点={}
        活动=bool(属性.get('active'))
        模式=节点['mode'] if 'mode' in 节点 else None
        上限='∞' if 模式!='normal' else (节点['maxRetries'] if 'maxRetries' in 节点 else None)
        原延迟=节点['delayMs'] if 'delayMs' in 节点 else 0
        延迟=round(原延迟 if 原延迟 is not None else 0)
        失败=节点['failure'] if 'failure' in 节点 else None
        if type(失败) is not dict:
            失败={}
        原消息=失败['message'] if 'message' in 失败 else None
        消息=原消息 if type(原消息) is str else ''
        return 重试规格(
            状态文=重试规格读取.重试状态文(节点,活动),
            次数=节点['retry'] if 'retry' in 节点 else None,
            上限=上限,
            延迟毫秒=延迟,
            失败文=消息,
            活动=活动,
        )


class 重试节点视图(组件):
    '重试链。把宿主安排的延迟锚到这次落地的时钟上'
    __样式表__=所有样式
    __监听事件__=(聊天变了,会话变了,投影变了)#这一条重试从节点数据来

    def __init__(自身,属性:dict|None=None,**关键字参数:object):
        '份额只归一一次，倒计时留到实例上'
        合并=dict(属性 if 属性 is not None else {})
        合并.update(关键字参数)
        super().__init__(合并)
        自身.截止=None
        自身.剩余=None
        自身.定时=None

    def 规格源(自身)->dict:
        '从节点数据里取出当前这一条重试'
        属性=自身.属性
        节点=属性['node'] if 'node' in 属性 and type(属性['node']) is dict else {}
        数据=节点['data'] if 'data' in 节点 and type(节点['data']) is dict else {}
        当前=数据['current'] if 'current' in 数据 and type(数据['current']) is dict else {}
        状态=当前['retryState'] if 'retryState' in 当前 else None
        return {'node':当前,'active':状态=='scheduled'}

    def 渲染(自身)->object:
        '状态句、延迟和失败原因。倒计时在渲染前按当前时点重算'
        规格=重试规格读取.读重试规格(自身.规格源())
        显示秒=自身.排钟(规格)
        句=(
            f'{规格.状态文}（{规格.次数}/{规格.上限}）'
            f' · {显示秒}s'
        )
        return details({
            'class':'retryRow','data-dsh-css':样式模块,
            'data-active':'true' if 规格.活动 else None,
        },
            summary({'class':'retrySummary','data-dsh-css':样式模块},
                span({
                    'class':'retryText',
                    'data-dsh-css':样式模块,
                    'role':'status',
                },闪烁文字(句,规格.活动))),
            div({'class':'retryDetails','data-dsh-css':样式模块},
                div({},
                    span({'class':'retryDetailLabel','data-dsh-css':样式模块},
                        text('重试延迟：')),
                    text(f'{规格.延迟毫秒}毫秒')),
                div({},
                    span({'class':'retryDetailLabel','data-dsh-css':样式模块},
                        text('失败原因：')),
                    text(规格.失败文))))

    def 排钟(自身,规格:重试规格)->int:
        '活动中的重试每 250 毫秒减一次秒数，交回这一轮该显示的秒'
        现在=int(时间模块.time()*1000)
        if 自身.截止 is None:
            节点=自身.规格源()['node']
            原延迟=节点['delayMs'] if 'delayMs' in 节点 else 0
            自身.截止=现在+int(原延迟 if 原延迟 is not None else 0)
        if 自身.定时 is not None and not 规格.活动:
            自身.定时()
            自身.定时=None
        if not 规格.活动:
            自身.剩余=None
            return 重试规格读取.重试秒(规格.延迟毫秒)
        自身.剩余=重试规格读取.重试秒(自身.截止-现在)
        if 自身.定时 is None and 自身.剩余>1:
            自身.定时=线程调度器.排间隔(倒计时间隔毫秒,自身.减)
        return 自身.剩余

    def 减(自身):
        '减到一秒就停'
        if 自身.截止 is None:
            return
        剩余=重试规格读取.重试秒(自身.截止-int(时间模块.time()*1000))
        if 剩余<=1 and 自身.定时 is not None:
            自身.定时()
            自身.定时=None
        自身.刷新()

    def 拆除(自身):
        '撤掉倒计时'
        定时=自身.定时
        自身.定时=None
        if 定时 is not None:
            定时()
        super().拆除()


@数据类(frozen=True)
class 回合错误规格:
    '终态失败形状。INTERRUPTED 不显示码；登出与中断用已停止。'
    标题:str='本轮运行失败'
    消息:str=''
    错误码:str|None=None


class 回合错误规格读取:
    '终态失败份额的归一'
    @staticmethod
    def 读回合错误规格(属性:dict)->回合错误规格:
        '份额只在这里读一次'
        节点=属性['node'] if 'node' in 属性 else None
        if type(节点) is not dict:
            节点={}
        数据=节点['data'] if 'data' in 节点 and type(节点['data']) is dict else 节点
        代码=数据['code'] if 'code' in 数据 else None
        #turn/end 落盘的 code。登出与进程中断用「已停止」，其余用运行失败
        标题='任务已停止' if 代码 in ('ACCOUNT_SIGNED_OUT','INTERRUPTED') else '本轮运行失败'
        原消息=数据['message'] if 'message' in 数据 else None
        消息=原消息 if type(原消息) is str else ''
        码文=None
        if 代码 is not None and 代码!='INTERRUPTED':
            码文=str(代码)
        return 回合错误规格(标题=标题,消息=消息,错误码=码文)


class 回合错误节点视图(组件):
    '回合终态失败。代码有无时增删 code'
    __样式表__=所有样式
    __监听事件__=(聊天变了,会话变了,投影变了)#错误内容从节点数据来

    def 渲染(自身)->object:
        '状态点、标题与消息，末尾接错误码'
        规格=回合错误规格读取.读回合错误规格(自身.属性)
        子=[
            span({'class':'turnErrorDot','data-dsh-css':样式模块},
                状态点标记(状态='error',附加类='turnErrorDot')),
            div({'class':'turnErrorCopy','data-dsh-css':样式模块},
                span({'class':'turnErrorTitle','data-dsh-css':样式模块},
                    text(规格.标题)),
                span({'class':'turnErrorMessage','data-dsh-css':样式模块},
                    text(规格.消息))),
        ]
        if 规格.错误码 is not None:
            子.append(code({'class':'turnErrorCode','data-dsh-css':样式模块},
                text(规格.错误码)))
        return div({
            'class':'turnErrorRow',
            'data-dsh-css':样式模块,
            'role':'status',
        },*子)


class 回合满令牌节点视图(组件):
    '输出令牌到顶'
    __样式表__=所有样式

    def 渲染(自身)->object:
        '警告点旁边的两句文字'
        return div({
            'class':'turnErrorRow',
            'data-dsh-css':样式模块,
            'role':'status',
        },
            span({'class':'turnErrorDot','data-dsh-css':样式模块},
                状态点标记(状态='warning',附加类='turnErrorDot')),
            div({'class':'turnErrorCopy','data-dsh-css':样式模块},
                span({'class':'maxTokensTitle','data-dsh-css':样式模块},
                    text('已达到输出 token 上限')),
                span({'class':'turnErrorMessage','data-dsh-css':样式模块},
                    text('回答被截断，已有输出保留在对话中。发送“继续”可让模型接着输出。'))))
