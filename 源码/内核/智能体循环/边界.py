'''一个会话的轮次与步骤边界。

阶段用三个类型表示，不用带 kind 键的字典：读字段前必须先 isinstance，漏写分支会当场
报错而不是静默拿到 None。
'''
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from traceback import extract_tb as 提取堆栈帧
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from dataclasses import dataclass as 数据类
lazy from functools import partial as 偏函数
lazy from ...工具.值 import 解析数据类,字段
lazy from ...模型后端.llm import 语言模型错误
lazy from ...模型后端.llm import 异常工具
lazy from ...依赖.工具 import 聚合错误
lazy from ..会话 import 轮次修复工具
lazy from ..智能体 import 下一步
lazy from .异常 import 循环错误
if 仅类型检查:
    from ..会话 import 会话
    from .驱动器 import 循环智能体

__all__=[
    '步骤位置','步骤坐标','失败事实','轮次已完成','轮次达到令牌上限','轮次被阻塞','轮次失败',
    '请求准备','空闲阶段','运行阶段','维护阶段','轮次收尾','步骤边界','轮次边界','轮次执行',
]

class 步骤位置:
    '当前打开的步骤号与本步结束原因。两者在步骤生命周期里都被改写，所以合成一处'
    __slots__=('编号','结束原因')

    def __init__(自身):
        '尚未打开任何步骤'
        自身.编号=0
        自身.结束原因=None

@数据类(frozen=True)
class 步骤坐标:
    '本步在哪一轮的第几步。写进事件时再拆成 turn 与 step'
    轮次:int
    步骤:int

    def 转字典(自身)->dict:
        '转成事件与瀑布载荷使用的 turn 与 step 键'
        return {'turn':自身.轮次,'step':自身.步骤}

@解析数据类(错误=循环错误)
class 失败事实:
    '轮次失败时的可序列化事实。可选字段缺席时写回的字典不写对应键'
    说明:str=字段(键名='message',最小长度=1)
    码:str=字段(键名='code',最小长度=1)
    状态:int|None=字段(键名='status',最小值=100,最大值=599,默认值=None)
    重试等待毫秒:float|None=字段(键名='providerRetryAfterMs',正数=True,默认值=None)
    请求标识:str|None=字段(键名='requestId',最小长度=1,默认值=None)
    卸载图片数:int|None=字段(键名='offloadImages',最小值=1,默认值=None)

@数据类(frozen=True)
class 轮次已完成:
    '一步完成且没有其他续跑原因'
    def 转字典(自身)->dict:
        '转成 turn/end 的 reason 线值'
        return {'kind':'completed'}

@数据类(frozen=True)
class 轮次达到令牌上限:
    '本步输出达到令牌上限，后续步骤不得把原因降级'
    def 转字典(自身)->dict:
        '转成 turn/end 的 reason 线值'
        return {'kind':'max-tokens'}

@数据类(frozen=True)
class 轮次被阻塞:
    '预步骤瀑布拒绝进入本步'
    def 转字典(自身)->dict:
        '转成 turn/end 的 reason 线值'
        return {'kind':'blocked'}

@数据类(frozen=True)
class 轮次失败:
    '轮次因异常失败，并携带可序列化失败事实'
    失败:失败事实
    def 转字典(自身)->dict:
        '转成 turn/end 的 reason 线值，错误载荷只写非缺席字段'
        return {'kind':'error','error':自身.失败.转字典()}

class 请求准备:
    '准备请求交回的配置，以及可选的已绑定调用。已准备调用携带分派回调，因此不做只读值冻结'
    __slots__=('配置','已准备调用')
    def __init__(自身,配置:dict,已准备调用:object=None):
        '记下配置与已绑定调用'
        自身.配置=配置
        自身.已准备调用=已准备调用

class 空闲阶段:
    '没有驱动器在跑'
    def __init__(自身,上次轮次:int):
        '记下上一次关闭的轮次'
        自身.上次轮次=上次轮次

class 运行阶段:
    '驱动器正跑着一轮'
    def __init__(自身,轮次:int,步骤:int=0,唤醒已闩:bool=False):
        '记下当前轮次、当前步骤与唤醒闩'
        自身.轮次=轮次
        自身.步骤=步骤
        自身.唤醒已闩=唤醒已闩

class 维护阶段:
    '非轮次维护窗口。对外仍算空闲'
    def __init__(自身,上次轮次:int):
        '记下上次轮次与唤醒闩'
        自身.上次轮次=上次轮次
        自身.唤醒已闩=False

class 轮次收尾:
    '一轮的收尾结局：要么交回是否续跑，要么带着异常退出'
    def __init__(自身):
        '初始为未定'
        自身.结束原因=None
        自身.错误=None
        自身.续跑=False

    def 定结局(自身,续跑:bool):
        '记下是否再跑一轮'
        自身.续跑=续跑

    def 定失败(自身,错误:object):
        '记下最终要抛出的异常'
        自身.错误=错误

    def 取结局(自身)->bool:
        '交出是否续跑；有异常则抛出'
        if 自身.错误 is not None:
            raise 自身.错误
        return 自身.续跑

class 步骤边界:
    '一步的耐久边界：进入写 step/start，退出写 step/end'
    __slots__=('会话','轮次号','步骤号')

    def __init__(自身,会话:会话,轮次号:int,步骤号:int):
        '记下写哪份会话与哪一步'
        自身.会话=会话
        自身.轮次号=轮次号
        自身.步骤号=步骤号

    def __enter__(自身)->步骤边界:
        '开步'
        自身.会话.追加('step/start',{'turn':自身.轮次号,'step':自身.步骤号})
        return 自身

    def __exit__(自身,异常类型:object,异常:object,回溯:object)->bool:
        '失败时先补记中断结果再关。补记失败与原失败合成异常组；关闭失败顶替原异常'
        待抛=异常
        if 异常 is not None:
            try:
                自身._补记未完成工具结果()
            except BaseException as 恢复错误:
                待抛=聚合错误([异常,恢复错误],'步骤失败，且未完成的工具结果没能补记')
        try:
            自身.会话.追加('step/end',{'turn':自身.轮次号,'step':自身.步骤号})
        except BaseException as 关闭错误:
            待抛=关闭错误
        if 待抛 is None or 待抛 is 异常:
            return False
        raise 待抛 from None

    def _补记未完成工具结果(自身):
        '为已启动而未落定的调用补一条中断结果；步骤与轮次的关闭由边界写'
        for 事件 in 轮次修复工具.打开轮次关闭器(list(自身.会话.events),{'kind':'interrupted'}):
            if 事件.类型!='tool/result':
                continue
            意图={'surfaceOp':'append'}
            if 事件.来源 is not None:
                意图['sourceEventSeqs']=list(事件.来源)
            自身.会话.追加('tool/result',事件.数据,意图)

class 轮次边界:
    '一轮的耐久边界：进入写 turn/start，退出写 turn/end'
    __slots__=('所有者','轮次号','收尾')

    def __init__(自身,所有者:循环智能体,轮次号:int,收尾:轮次收尾):
        '记下驱动器、轮次号与收尾盒'
        自身.所有者=所有者
        自身.轮次号=轮次号
        自身.收尾=收尾

    def __enter__(自身)->轮次边界:
        '开轮'
        自身.所有者.session.追加('turn/start',{'turn':自身.轮次号})
        return 自身

    def __exit__(自身,异常类型:object,异常:object,回溯:object)->bool:
        '失败时先报 agent/error 再关轮。关轮失败顶替原异常，且不向调用方重抛'
        收尾=自身.收尾
        if 异常 is None:
            try:
                自身._写轮次结束()
            except BaseException as 关闭错误:
                收尾.定失败(关闭错误)
            return False
        if isinstance(异常,语言模型错误):
            失败=失败事实.解析(异常.failure)
        else:
            失败=失败事实(异常工具.错误链(异常),'UNKNOWN')
        收尾.结束原因=轮次失败(失败)
        待抛=异常
        try:
            自身.所有者.抛错误(异常)
        except BaseException as 报告后错误:
            待抛=报告后错误
        try:
            自身._写轮次结束()
        except BaseException as 关闭错误:
            待抛=关闭错误
        收尾.定失败(待抛)
        return True

    def _写轮次结束(自身):
        '追加 turn/end'
        原因=自身.收尾.结束原因
        if 原因 is None:
            线值=None
        elif isinstance(原因,(轮次已完成,轮次达到令牌上限,轮次被阻塞,轮次失败)):
            线值=原因.转字典()
        else:
            raise 循环错误(f'轮次结束原因类型不认识：{type(原因).__name__}')
        自身.所有者.session.追加(
            'turn/end',{'turn':自身.轮次号,'reason':线值}
        )

class 轮次执行:
    '一轮的执行：步骤推进、收尾结局与失败收口。取代原先相互调用的闭包网'
    __slots__=('所有者','轮次号','收尾','本步','目标','还要跑')

    def __init__(自身,所有者:循环智能体,轮次号:int,收尾:轮次收尾,本步:步骤位置):
        '记下本轮的全部可变状态'
        自身.所有者=所有者
        自身.轮次号=轮次号
        自身.收尾=收尾
        自身.本步=本步
        自身.目标=None
        自身.还要跑=True

    def 跑(自身,目标:object):
        '逐步骤推进，直到收轮。每步都在发起方上下文里执行'
        自身.目标=目标
        注册表=自身.所有者.循环上下文.agents
        while 自身.还要跑:
            try:
                注册表.带发起方(自身.所有者,偏函数(自身._跑一步))
            except BaseException as 错误:
                自身._以失败收轮(错误)
                return
            if not 自身.还要跑:
                return
            自身.目标=下一步

    def _跑一步(自身):
        '预步骤、开步骤、跑一步，再决定下一步还是收轮'
        所有者=自身.所有者
        阶段=所有者.阶段
        # 开步之前：拒绝、空消息或零步无输入都可以直接收轮
        try:
            步骤号=阶段.步骤+1
            决定=所有者.预步骤(自身.目标,步骤坐标(自身.轮次号,步骤号))
            if 决定['kind']=='reject':
                自身.收尾.结束原因=轮次被阻塞()
                自身._收轮(False)
                return
            消息列表=决定['messages'] if 'messages' in 决定 and 决定['messages'] is not None else []
            if 自身.收尾.结束原因 is not None and len(消息列表)==0:
                自身._以后续检查收轮()
                return
            if 阶段.步骤==0 and len(消息列表)==0:
                自身.收尾.结束原因=轮次已完成()
                自身._收轮(False)
                return
        except BaseException as 错误:
            自身._以失败收轮(错误)
            return

        # 步骤边界里跑一步；失败由收轮收口，成功再决定是否继续
        try:
            with 步骤边界(所有者.session,自身.轮次号,步骤号):
                阶段.步骤=步骤号
                自身.本步.编号=步骤号
                结束原因=所有者.一步(决定)
        except BaseException as 错误:
            自身._以失败收轮(错误)
            return
        自身.本步.结束原因=结束原因
        自身._继续()

    def _继续(自身):
        '步骤成功后：按结束原因决定收轮或继续下一步'
        所有者=自身.所有者
        try:
            if 自身.收尾.结束原因 is None or not isinstance(自身.收尾.结束原因,轮次达到令牌上限):
                自身.收尾.结束原因=自身.本步.结束原因
            if 自身.收尾.结束原因 is not None and len(所有者.inbox.下一步队列)==0:
                所有者.派发.串行('agent/turn-stopping',{'turn':自身.轮次号})
            if 自身.收尾.结束原因 is not None and len(所有者.inbox.下一步队列)==0:
                自身._以后续检查收轮()
        except BaseException as 错误:
            自身._以失败收轮(错误)

    def _收轮(自身,续跑:bool):
        '定下结局；turn/end 由轮次边界统一写'
        自身.收尾.定结局(续跑)
        自身.还要跑=False

    def _以后续检查收轮(自身):
        '按收件箱是否还有工作决定续跑'
        if not 自身.所有者.inbox.有待处理:
            自身._收轮(False)
            return
        阶段=自身.所有者.阶段
        阶段.唤醒已闩=False
        阶段.步骤=0
        自身._收轮(True)

    def _以失败收轮(自身,错误:object):
        '记下失败结局并报告；turn/end 由轮次边界统一写'
        自身.收尾.结束原因=自身._失败原因(错误)
        待抛=错误
        try:
            自身.所有者.抛错误(错误)
        except BaseException as 报告后错误:
            待抛=报告后错误
        自身.收尾.定失败(待抛)
        自身.还要跑=False

    @staticmethod
    def _失败原因(错误:object)->轮次失败:
        '把一次失败收成 turn/end 的 reason 载荷'
        if isinstance(错误,语言模型错误):
            return 轮次失败(失败事实.解析(错误.failure))
        帧列表=[]
        for 帧 in 提取堆栈帧(错误.__traceback__):
            if '源码' not in 帧.filename:
                continue
            片=帧.filename.replace('\\','/').split('/源码/')[-1].split('/')
            帧名=片[-2] if 片[-1]=='__init__.py' and len(片)>=2 else 片[-1]
            帧列表.append(f'{帧名}:{帧.lineno}')
        位置='<'.join(reversed(帧列表[-3:]))
        消息=异常工具.错误链(错误) if 位置=='' else 位置+' '+异常工具.错误链(错误)
        return 轮次失败(失败事实(消息,'UNKNOWN'))
