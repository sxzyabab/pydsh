from __future__ import annotations
lazy import threading
lazy from collections.abc import Callable as 可调用
lazy from ...基础设施.通用工具 import 重载运算符
lazy from .调用日志 import 调用日志库
lazy from .命名空间代理 import 远程代理
lazy from .流脚本 import (
    模拟流,
    远程模拟错误工具,
)
lazy from .异常 import 远程模拟错误

事件端点='$events'#Gateway 事件端点

def 成功信封(值:object)->dict:
    'Remote 成功信封 `{ ok: true, value }`'
    return {'ok':True,'value':值}

class 打开等待:
    '等待某端点打开达到指定次数'

    def __init__(自身,端点:str,次数:int,任务:object):
        '记下端点、次数与打开闩'
        自身.端点=端点
        自身.次数=次数
        自身.任务=任务

class 间谍函数:
    '记录调用并可覆盖实现的测试间谍'

    def __init__(自身,初始实现:可调用):
        '用初始实现构造'
        自身._初始实现=初始实现
        自身._实现=初始实现
        自身._队列=[]
        自身.调用表=[]

    @重载运算符('()')
    def 调用(自身,*位置参数:object,**关键字参数:object)->object:
        '记录本次调用并走一次队列或当前实现'
        if '信号' in 关键字参数 and 关键字参数['信号'] is not None:
            自身.调用表.append(位置参数+(关键字参数['信号'],))
        else:
            自身.调用表.append(位置参数)
        if len(自身._队列)>0:
            动作=自身._队列.pop(0)
            return 动作(*位置参数,**关键字参数)
        return 自身._实现(*位置参数,**关键字参数)

    def 设实现(自身,实现:可调用)->间谍函数:
        '替换当前实现'
        自身._实现=实现
        return 自身

    def 设返回值(自身,值:object)->间谍函数:
        '持续返回给定值'
        def 固定(*位置参数:object,**关键字参数:object)->object:
            '忽略参数返回固定值'
            return 值
        自身._实现=固定
        return 自身

    def 排队返回值(自身,值:object)->间谍函数:
        '排队一次返回值'
        def 一次(*位置参数:object,**关键字参数:object)->object:
            '返回排队值一次'
            return 值
        自身._队列.append(一次)
        return 自身

    def 设抛出(自身,错误:object)->间谍函数:
        '持续抛出给定错误'
        def 抛(*位置参数:object,**关键字参数:object):
            '忽略参数抛错'
            raise 错误
        自身._实现=抛
        return 自身

    def 清除调用(自身)->间谍函数:
        '保留实现与队列，只清调用表'
        自身.调用表=[]
        return 自身

    def 重置实现(自身)->间谍函数:
        '清除覆盖并恢复初始实现'
        自身._实现=自身._初始实现
        自身._队列=[]
        自身.调用表=[]
        return 自身

class 活流控制:
    '已登记脚本打开的流的控制与同步；原生覆盖排除在外'

    def __init__(自身,模拟:远程模拟):
        '挂上所属模拟'
        自身._模拟=模拟

    def 推入(自身,端点:str,项:object,条件:可调用|None=None)->int:
        '向端点上每条打开的流推入一项，可按打开参数过滤'
        def 动作(流:模拟流):
            '推入一项'
            流.推入(项)
        return 自身._模拟._对每条打开(端点,条件,动作)

    def 结束(自身,端点:str,条件:可调用|None=None)->int:
        '结束每条匹配的打开流'
        def 动作(流:模拟流):
            '结束该流'
            流.结束()
        return 自身._模拟._对每条打开(端点,条件,动作)

    def 失败(自身,端点:str,错误:object,条件:可调用|None=None)->int:
        '让每条匹配的打开流以错误失败'
        def 动作(流:模拟流):
            '失败该流'
            流.失败(错误)
        return 自身._模拟._对每条打开(端点,条件,动作)

    def 等到打开(自身,端点:str,次数:int):
        '已登记脚本合计打开端点至少指定次数后返回'
        with 自身._模拟._锁:
            if len(自身._模拟.日志库.流列表(端点))>=次数:
                return
            闩=threading.Event()
            自身._模拟._打开等待表.append(打开等待(端点,次数,闩))
        闩.wait()#调用线程等到别的线程打开

    def 等到排空(自身,端点:str,条件:可调用|None=None):
        '每条匹配流的消费方都已拉完迄今推入的全部内容'
        匹配=自身._模拟._匹配(端点,条件)
        闩列表=[流._排空闩() for 流 in 匹配]
        for 闩 in 闩列表:
            闩.wait()

class 连接载体面:
    '`__DSH_TRANSPORT__.rpc` 读取的 Connection 面'

    def __init__(自身,调用:可调用,打开流:可调用):
        '一次性挂上框架槽 call / open'
        自身.call=调用
        自身.open=打开流

class 远程模拟:
    '端点具名 Remote mock，分发和打开是核心'

    def __init__(自身):
        '组装默认表、间谍、日志与载体面'
        自身.一元默认={}
        自身.脚本表={}
        自身._活流=[]
        自身._打开等待表=[]
        自身._锁=threading.Lock()
        自身.日志库=调用日志库()
        自身._一元间谍表={}
        自身._流间谍表={}
        def 选取(端点:str)->间谍函数:
            '按已配置模式选取端点间谍'
            if 自身.取模式(端点)=='stream':
                return 自身._流间谍(端点)
            return 自身._一元间谍(端点)
        自身._代理=远程代理(选取)
        自身.远程=自身._代理
        自身.日志=自身.日志库
        自身.活流=活流控制(自身)
        自身.rpc=连接载体面(自身._载体调用,自身._载体打开)

    @classmethod
    def 创建(类,选项:dict|None=None)->远程模拟:
        '创建 mock：`$events` 流用一条就绪帧应答打开并保持打开'
        if 选项 is None:
            选项={}
        模拟=类()
        if '主机' in 选项 and 选项['主机'] is not None:
            主机=选项['主机']
        else:
            主机={'home':'/home/mock'}
        世代=[0]
        def 就绪脚本(_参数:object,流:模拟流):
            '推入一条 ready 帧并保持打开'
            世代[0]+=1
            流.推入({'type':'ready','clientId':f'mock-client-{str(世代[0])}','host':主机})
        return 模拟.登记流(事件端点,就绪脚本)

    def 登记一元(自身,端点:str,规则:object)->远程模拟:
        '设置端点的默认应答或位置处理函数，不改其原生间谍覆盖'
        自身.一元默认[端点]=规则
        return 自身

    def 登记流(自身,端点:str,脚本:可调用|None=None)->远程模拟:
        '把端点声明为流；若提供脚本则替换默认脚本'
        if 脚本 is not None or 端点 not in 自身.脚本表:
            自身.脚本表[端点]=脚本
        return 自身

    def 装载(自身,表:dict)->远程模拟:
        '登记端点默认，不改原生间谍覆盖'
        if 'unary' in 表 and 表['unary'] is not None:
            for 端点,规则 in 表['unary'].items():
                自身.登记一元(端点,规则)
        if 'streams' in 表 and 表['streams'] is not None:
            for 端点 in 表['streams']:
                自身.登记流(端点)
        if 'stream' in 表 and 表['stream'] is not None:
            for 端点,脚本 in 表['stream'].items():
                自身.登记流(端点,脚本)
        return 自身

    def 取模式(自身,端点:str)->str|None:
        '端点是已声明流还是有一元规则；未登记则为 None'
        if 端点 in 自身.脚本表:
            return 'stream'
        if 端点 in 自身.一元默认:
            return 'unary'
        return None

    def 端点列表(自身)->list:
        '已登记端点与已访问代理方法，已排序'
        名称集=set(自身.脚本表.keys())
        for 端点 in 自身.一元默认:
            名称集.add(端点)
        for 命名空间,方法空间 in 自身._代理.items():
            for 方法名 in 方法空间.keys():
                名称集.add(f'{命名空间}/{方法名}')
        return sorted(名称集)

    def 分发(自身,端点:str,参数:object)->object:
        '用已登记规则的值原样应答一次一元调用'
        try:
            应答=自身._一元间谍(端点)(*参数)
        except 远程模拟错误 as 错误:
            if 错误.种类=='missing-unary':
                raise 错误
            记录=自身.日志库.记调用(端点,参数)
            记录.状态='failed'
            记录.结果=错误
            raise 错误
        except BaseException as 错误:
            包装=远程模拟错误工具.转错误(错误)
            记录=自身.日志库.记调用(端点,参数)
            记录.状态='failed'
            记录.结果=包装
            raise 包装
        记录=自身.日志库.记调用(端点,参数)
        记录.结果=应答
        记录.状态='answered'
        return 记录.结果

    def 打开(自身,端点:str,参数:object,信号:object=None)->object:
        '经端点的原生间谍打开；默认把已登记脚本跑成受控流'
        return 自身._流间谍(端点)(*参数,信号=信号)

    def 断言无漏配(自身):
        '任何请求没找到规则时抛错，点名这些端点与已登记端点'
        漏配=自身.日志库.漏配列表()
        if len(漏配)==0:
            return
        行表=[]
        for 条目 in 漏配:
            行表.append(f'  {条目.端点} ({条目.模式})')
        raise 远程模拟错误(f"remote-mock: {str(len(漏配))} unmatched request(s):\n"+'\n'.join(行表)+f"\nregistered: {', '.join(自身.端点列表())}")

    def _一元间谍(自身,端点:str)->间谍函数:
        '端点的一元间谍；初始实现读取当前默认'
        if 端点 in 自身._一元间谍表:
            return 自身._一元间谍表[端点]
        def 默认(*位置参数:object,**关键字参数:object)->object:
            '读当前一元默认'
            return 自身._一元应答(端点,位置参数)
        间谍=间谍函数(默认)
        自身._一元间谍表[端点]=间谍
        return 间谍

    def _一元应答(自身,端点:str,参数:object)->object:
        '按已登记规则计算一元应答'
        if 端点 not in 自身.一元默认:
            自身.日志库.记漏配(端点,'unary')
            raise 远程模拟错误(自身._无规则文案(端点),'missing-unary')
        规则=自身.一元默认[端点]
        if callable(规则):
            return 规则(*参数)
        return 规则

    def _流间谍(自身,端点:str)->间谍函数:
        '端点的流间谍；初始实现打开已登记脚本'
        if 端点 in 自身._流间谍表:
            return 自身._流间谍表[端点]
        def 默认(*位置参数:object,信号:object=None)->模拟流:
            '剥出取消信号后打开脚本'
            if 信号 is None:
                信号=threading.Event()
                信号.原因=None#还没有中止原因
            return 自身._打开脚本(端点,位置参数,信号)
        间谍=间谍函数(默认)
        自身._流间谍表[端点]=间谍
        return 间谍

    def _打开脚本(自身,端点:str,参数:object,信号:object)->模拟流:
        '按已登记脚本打开受控流'
        脚本=自身.脚本表[端点] if 端点 in 自身.脚本表 else None
        if 脚本 is None:
            自身.日志库.记漏配(端点,'stream')
            raise 远程模拟错误(自身._无规则文案(端点))
        流=模拟流(自身.日志库.记流(端点,参数),信号)
        with 自身._锁:
            自身._活流.append(流)
            自身._唤醒已打开(端点)
        流.执行脚本(脚本,参数)
        return 流

    def _无规则文案(自身,端点:str)->str:
        '无规则诊断文案'
        return f"remote-mock: {端点} 没有规则；已登记：{', '.join(自身.端点列表())}"

    def _匹配(自身,端点:str,条件:可调用|None)->list:
        '端点上仍打开或仍持有未拉项的流；其余忘掉'
        with 自身._锁:
            留下=[]
            for 流 in 自身._活流:
                if 流.记录.状态=='open' or 流.排队数>0:
                    留下.append(流)
            自身._活流=留下
            结果=[]
            for 流 in 自身._活流:
                if 流.记录.端点!=端点:
                    continue
                if 条件 is None or 条件(流.记录.参数):
                    结果.append(流)
            return 结果

    def _对每条打开(自身,端点:str,条件:可调用|None,动作:可调用)->int:
        '对每条仍打开的匹配流执行动作，返回条数'
        目标=[]
        for 流 in 自身._匹配(端点,条件):
            if 流.记录.状态=='open':
                目标.append(流)
        for 流 in 目标:
            动作(流)
        return len(目标)

    def _唤醒已打开(自身,端点:str):
        '兑现已满足次数的打开等待'
        已打开=len(自身.日志库.流列表(端点))
        就绪=[]
        留下=[]
        for 等待者 in 自身._打开等待表:
            if 等待者.端点==端点 and 已打开>=等待者.次数:
                就绪.append(等待者)
            else:
                留下.append(等待者)
        自身._打开等待表=留下
        for 等待者 in 就绪:
            等待者.任务.set()

    def _载体调用(自身,_通道:object,端点:str,载荷:object,信号:object=None)->object:
        '载体 call：分发'
        参数=远程模拟载荷工具.载荷参数(端点,载荷)
        return 自身.分发(端点,参数)

    def _载体打开(自身,_通道:object,端点:str,载荷:object,信号:object=None)->object:
        '载体 open：打开脚本流'
        return 自身.打开(端点,远程模拟载荷工具.载荷参数(端点,载荷),信号)

class 远程模拟载荷工具:
    '从载体载荷取出位置参数'

    @staticmethod
    def 载荷参数(端点:str,载荷:object)->list:
        '从载体载荷取出位置参数：整机代理发送的数组，或 Gateway 自身端点发送的那一个对象'
        if isinstance(载荷,dict) and 'args' in 载荷:
            参数=载荷['args']
            if isinstance(参数,(list,tuple)):
                return list(参数)
            if isinstance(参数,dict):
                return [参数]
        raise 远程模拟错误(f'remote-mock：{端点} 的载荷必须是 {{ args: unknown[] | object }}')
