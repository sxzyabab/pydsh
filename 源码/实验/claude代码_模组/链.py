'一条事件的钩子链。钩子抛错、超时或没给出对象就跳过；已经调用过 next 时保留底下的结果'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy import threading,time
lazy from .值 import 值工具
lazy from .匹配器 import 匹配器工具
lazy from ...基础设施.通用工具 import 重载运算符

__all__=['钩子超时错误','改写被拒错误','引擎来源','派发','压入时钟','弹出时钟','最内时钟']

_时钟局部=threading.local()#当前线程上、由外到内的预算时钟

def 压入时钟(时钟:预算时钟):
    '钩子开始时压入它的预算时钟'
    栈=getattr(_时钟局部,'栈',None)
    if 栈 is None:
        栈=[]
        _时钟局部.栈=栈
    栈.append(时钟)

def 弹出时钟():
    '钩子结束时弹出'
    栈=getattr(_时钟局部,'栈',None)
    if 栈:
        栈.pop()

def 最内时钟()->预算时钟|None:
    '正在跑的最内层钩子的时钟；没有则 None'
    栈=getattr(_时钟局部,'栈',None)
    if not 栈:
        return None
    return 栈[-1]

class 钩子超时错误(Exception):
    '钩子自己的运行时间用完了'
    def __init__(自身,预算毫秒:object):
        '记下上限'
        super().__init__('跑过了它的 '+str(预算毫秒)+' 毫秒上限')
        自身.预算毫秒=预算毫秒

class 改写被拒错误(Exception):
    '钩子要求的改写这个宿主不提供'
    def __init__(自身,原因:str):
        '记下原因'
        super().__init__(原因)

class 无结果错误(Exception):
    '钩子结算时没有给出结果对象'
    def __init__(自身):
        '固定文案'
        super().__init__('没有返回结果')

引擎来源={'plugin':'engine','tier':'core'}

class 预算时钟:
    '只计忙的时间。next 与 $ 暂停，sleep 不暂停'
    def __init__(自身,毫秒:object):
        '毫秒是这份钩子的上限'
        自身.毫秒=毫秒
        自身.累计毫秒=0
        自身.忙起=None
        自身.暂停数=0
        自身.已停=False

    def 剩余毫秒(自身)->int|float:
        '离到点还剩多少毫秒'
        忙=0 if 自身.忙起 is None else time.perf_counter()*1000-自身.忙起
        剩余=自身.毫秒-自身.累计毫秒-忙
        if 剩余<0:
            return 0
        return 剩余

    def 到点(自身)->bool:
        '正在计时并且时间已经用完'
        return (not 自身.已停) and 自身.忙起 is not None and 自身.剩余毫秒()<=0

    def 开始(自身):
        '从现在起算忙'
        if 自身.已停:
            return
        自身.忙起=time.perf_counter()*1000

    def 暂停(自身):
        '等待 next 或 $ 时停表。嵌套暂停要逐层恢复'
        if 自身.已停:
            return
        自身.暂停数+=1
        if 自身.忙起 is not None:
            自身.累计毫秒+=time.perf_counter()*1000-自身.忙起
            自身.忙起=None

    def 恢复(自身):
        '等待结束，最外层恢复时继续计时'
        if 自身.已停 or 自身.暂停数==0:
            return
        自身.暂停数-=1
        if 自身.暂停数==0:
            自身.忙起=time.perf_counter()*1000

    def 停止(自身):
        '钩子已结算，之后不能再到点'
        if 自身.忙起 is not None:
            自身.累计毫秒+=time.perf_counter()*1000-自身.忙起
        自身.已停=True
        自身.忙起=None

class 预算视图:
    'next.budget。字段名保持 ms 与 remainingMs'
    def __init__(自身,毫秒:object,时钟:预算时钟):
        '毫秒是上限，时钟给出剩余'
        自身.ms=毫秒
        自身._时钟=时钟

    @property
    def remainingMs(自身)->int|float:
        '现在还剩的毫秒'
        return 自身._时钟.剩余毫秒()

def 失败分类(错误:object)->dict:
    '跳过一行的尾巴，以及 .catch 看见的 kind 与 message'
    if isinstance(错误,钩子超时错误):
        return {'kind':'timeout','message':错误.args[0],'line':'超时，'+错误.args[0]}
    if isinstance(错误,(无结果错误,改写被拒错误)):#这两种直接用消息
        return {'kind':'throw','message':错误.args[0],'line':错误.args[0]}
    if isinstance(错误,BaseException):
        名=type(错误).__name__
        文本=值工具.消息(错误)
        return {'kind':'throw','message':名+': '+文本,'line':'抛出了 '+名+': '+文本}
    return {'kind':'throw','message':值工具.消息(错误),'line':'抛出了 '+值工具.消息(错误)}

class 下一步:
    '模组读 signal、origin、budget、to、error、called'
    def __init__(自身,调用:可调用,信号:object,来源:dict,预算毫秒:object,时钟:预算时钟,跳层文案:str):
        '调用是真正往下走的函数'
        自身._调用=调用
        自身.signal=信号
        自身.origin=来源
        自身.budget=预算视图(预算毫秒,时钟)
        自身.error=None#只有 .catch 才有
        自身.called=False
        自身._跳层文案=跳层文案#to 抛错时用的文案

    @重载运算符('()')
    def 调用(自身,事件:object)->object:
        '往下跑'
        return 自身._调用(事件)

    def to(自身,*位置参数:object):
        '跳层不提供，调用必定抛错'
        raise RuntimeError(自身._跳层文案)

def 派发(请求:dict)->object:
    '从最外层钩子跑到引擎行为。next 会阻塞到它底下结束'
    钩子们=请求['hooks']

    def 从(下标:int,输入:object)->object:
        '从这一下标往下，跳过匹配器没中的钩子'
        序号=下标
        while 序号<len(钩子们):
            钩子=钩子们[序号]
            匹配器=钩子['matcher']
            if 匹配器 is not None and not 匹配器工具.匹配器命中(匹配器,输入):
                序号+=1
                continue
            return 跑钩子(钩子,序号,输入)
        return 请求['core'](输入)

    def 跑钩子(钩子:dict,下标:int,输入:object)->object:
        '跑一条钩子。失败则试 .catch，再不行就用底下已经跑出的结果'
        冻结=值工具.深冻结值(输入)
        时钟=预算时钟(请求['budgetMs'])
        状态={'放弃':False,'调用过':False,'底下':None,'底下错':None,'拒绝':None}#内层 next 与 catch 共用
        def 调用(事件:object)->object:
            '一次 next。第二次把第一次的结果交回去'
            状态['调用过']=True
            if 状态['底下']=='完成':
                return 状态['底下值']
            if 状态['底下']=='失败':
                raise 状态['底下错']
            if 状态['放弃']:
                return None
            校验=请求.get('validateNext')
            if 校验 is not None:
                try:
                    校验(事件,钩子)
                except Exception as 错误:
                    拒绝=错误 if isinstance(错误,Exception) else RuntimeError(值工具.消息(错误))
                    状态['拒绝']={'error':拒绝}
                    raise 拒绝
            时钟.暂停()#等待底下不计入这条钩子
            状态['底下']='进行'
            try:
                状态['底下值']=从(下标+1,事件)
                状态['底下']='完成'
                return 状态['底下值']
            except Exception as 错误:
                状态['底下错']=错误
                状态['底下']='失败'
                raise
            finally:
                时钟.恢复()
        下一步对象=下一步(
            调用,请求['signal'],请求['origin'],请求['budgetMs'],时钟,
            'next.to 只对 prependPlugins 或 appendPlugins 里的模组可用',
        )
        接口=请求['api'](钩子,时钟)
        时钟.开始()
        压入时钟(时钟)#供 $.clock.sleep 查看
        #给出结果对象才采纳；失败则跳过这一层
        try:
            try:
                结果=钩子['hook'](接口,冻结,下一步对象)
                if not 值工具.是结果对象(结果):
                    raise 无结果错误()
                时钟.停止()
                if 状态['底下']=='失败':#钩子自己接住了底下的失败，事件仍用钩子的答案
                    请求['report'](钩子['mod']['name']+'：'+请求['event']+'：钩子已经给出答案之后，底下的链失败了：'+值工具.消息(状态['底下错']))
                return 结果
            except Exception as 错误:
                状态['放弃']=True#后续 next 不再新开底下
                if 状态['底下错'] is not None and 错误 is 状态['底下错']:#失败的是引擎或更底层
                    raise
                用=状态['拒绝']['error'] if 状态['拒绝'] is not None and 错误 is 状态['拒绝']['error'] else 错误#改写被拒优先
                失败=失败分类(用)
                报过的种类=钩子['reported']
                if 失败['kind'] not in 报过的种类:#每种报一次
                    报过的种类.add(失败['kind'])
                    请求['report'](钩子['mod']['name']+'：'+请求['event']+' 钩子被跳过：'+失败['line'])
                if 钩子['catchHandler'] is not None:
                    答出=跑捕获(钩子,下标,冻结,{'kind':失败['kind'],'message':失败['message']},状态)
                    if 答出 is not None or 状态.get('捕获答了') is True:#null 也是答案
                        return 状态.get('捕获值',答出)
                if 状态['底下']=='完成':
                    return 状态['底下值']
                if 状态['底下']=='失败':
                    raise 状态['底下错']
                return 从(下标+1,输入)#用钩子收到的入参继续
        finally:
            时钟.停止()
            弹出时钟()

    def 跑捕获(钩子:dict,下标:int,输入:object,失败:dict,状态:dict)->object:
        '失败钩子的 .catch。已经跑过的底下不会再跑第二次'
        时钟=预算时钟(请求['catchBudgetMs'])
        处理放弃=False
        def 调用(事件:object)->object:
            '处理函数的 next，和钩子共用底下状态'
            if 状态['底下']=='完成':
                return 状态['底下值']
            if 状态['底下']=='失败':
                raise 状态['底下错']
            if 处理放弃:
                return None
            校验=请求.get('validateNext')
            if 校验 is not None:
                try:
                    校验(事件,钩子)
                except Exception as 错误:
                    raise 错误 if isinstance(错误,Exception) else RuntimeError(值工具.消息(错误))
            时钟.暂停()#等待不计入处理函数
            状态['底下']='进行'
            try:
                状态['底下值']=从(下标+1,事件)
                状态['底下']='完成'
                return 状态['底下值']
            except Exception as 错误:
                状态['底下错']=错误
                状态['底下']='失败'
                raise
            finally:
                时钟.恢复()
        下一步对象=下一步(
            调用,请求['signal'],请求['origin'],请求['catchBudgetMs'],时钟,
            'next.to 在 .catch 处理函数里不可用',
        )
        下一步对象.error=失败
        下一步对象.called=状态['调用过']
        接口=请求['api'](钩子,时钟)
        时钟.开始()
        压入时钟(时钟)
        #给出对象才算答上，自己失败只记一行
        try:
            try:
                处理=钩子['catchHandler']
                结果=处理(接口,输入,下一步对象)
                if 值工具.是结果对象(结果):#对象，含 null
                    状态['捕获答了']=True#连 None 也算答了
                    状态['捕获值']=结果
                    return 结果
            except Exception as 错误:
                请求['report'](钩子['mod']['name']+'：'+请求['event']+' .catch 处理函数被跳过：'+失败分类(错误)['line'])
            return None
        finally:
            处理放弃=True#不再新开底下
            时钟.停止()
            弹出时钟()

    return 从(0,请求['input'])
