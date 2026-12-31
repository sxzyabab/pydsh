'一次可作答的审批：界面要的呈现，以及决定与委托的结算'
from __future__ import annotations
lazy import threading
lazy from dataclasses import dataclass as 数据类
lazy from ..异常 import 审批错误,审批委托#委托标记

__all__=['审批呈现','待决审批']

下一审批键=0#渲染身份序号，从 1 开始用


@数据类(frozen=True)
class 审批呈现:
    '审批请求交给界面的那几项。请求边界上的 dict 只在这里读一次'
    工具名:str
    调用标识:str|None=None
    理由:str|None=None
    展示理由:object=None

    @classmethod
    def 从请求(类,请求:dict)->审批呈现:
        'approval/request 的载荷收成呈现。toolName 必填，其余缺席时不带内容'
        return 类(
            工具名=请求['toolName'],
            调用标识=请求['callId'] if 'callId' in 请求 else None,
            理由=请求['reason'] if 'reason' in 请求 else None,
            展示理由=请求['displayReason'] if 'displayReason' in 请求 else None)

    def 标题文(自身)->str:
        '''有中文展示句就用展示句，其次审计理由，都没有就用越权执行这句中文。

        展示理由也可能是按语言分表的那种，卡片不认它，退到审计理由。'''
        if type(自身.展示理由) is str:
            return 自身.展示理由#请求方已经给了成句的中文
        if 自身.理由 is not None:
            return 自身.理由#请求方或审查器写的审计理由
        return f'工具 {自身.工具名} 请求越权执行'#中文表原文


class 待决审批:
    '会话里一条还没作答的审批。kind、key、sessionId 给会话待处理交互用'
    def __init__(自身,会话标识:object,呈现:审批呈现):
        '记下会话与呈现，结算闸与委托身份一次备好'
        global 下一审批键
        下一审批键+=1#下一次用新键
        自身.kind='approval'#域判别
        自身.key='approval:'+str(下一审批键)#渲染键
        自身.sessionId=会话标识#所属会话
        自身.呈现=呈现#界面要的几项
        自身._完成=threading.Event()#结算后门闩
        自身._值=None#用户决定
        自身._已委托=False#交给下一环了，没有决定
        自身._委托身份=object()#这一次委托的身份
        自身._已结算=False#是否已经结算

    @property
    def 可作答(自身)->bool:
        '还没结算就可以作答'
        return not 自身._已结算

    @property
    def 结果(自身)->object:
        '阻塞到作答或委托。委托抛审批委托，其余交回用户决定'
        自身._完成.wait()#等到结算
        if 自身._已委托:
            raise 审批委托(自身._委托身份)#交给上一层识别委托
        return 自身._值#用户决定

    def 作答(自身,结果:object):
        '用用户的决定结束这次瀑布'
        自身.收尾(结果,False)

    def 委托(自身):
        '把还没作答的请求交给瀑布下一环'
        if 自身._已结算:
            return#已经结束
        自身.收尾(None,True)

    def 是委托(自身,原因:object)->bool:
        '这个失败是不是本次委托'
        return isinstance(原因,审批委托) and 原因.标记 is 自身._委托身份

    def 收尾(自身,值:object,已委托:bool):
        '只允许结算一次。先记上决定或委托，再放行等待'
        if 自身._已结算:
            raise 审批错误('审批 '+自身.key+' 已经结算过')#二次结算
        自身._已结算=True#先记上，之后不再接受第二次
        自身._值=值#决定
        自身._已委托=已委托#交给下一环时没有决定
        自身._完成.set()#放行
