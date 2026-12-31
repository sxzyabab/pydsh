'已加载的模组、引擎引发的事件，以及模组 $ 调用再引发的事件。不依赖 Cordis'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import threading
lazy from ...基础设施.通用工具 import 当前毫秒
lazy from ...工具.线程调度 import 线程调度器
lazy from ...基础设施.通用工具 import 重载运算符,是否有限数
lazy from .链 import 派发,引擎来源,钩子超时错误,最内时钟
lazy from .接口 import 创建模组接口
lazy from .值 import 值工具
lazy from .模块 import 钩子注册表,登记模组
if 仅类型检查:
    from .链 import 预算时钟

__all__=['操作被拒错误','模组引擎']

class 操作被拒错误(Exception):
    '引擎行为用 { deny } 回答一次 $ 调用'
    def __init__(自身,原因:str):
        '原因会变成调用方看见的拒绝文本'
        super().__init__(原因)
        自身.原因=原因

class 引擎工具:
    '钩子预算下的等待，以及 $.state 的槽名'

    @staticmethod
    def 睡眠除非(毫秒:int|float):
        '等待毫秒，或在钩子预算到点时失败。同步代码中间插不进超时，只在等待处检查'
        截止=time.monotonic()+毫秒/1000
        while True:
            时钟=最内时钟()
            if 时钟 is not None and 时钟.到点():
                raise 钩子超时错误(时钟.毫秒)
            剩余=截止-time.monotonic()
            if 剩余<=0:
                return
            步=剩余 if 剩余<0.05 else 0.05#最多 50 毫秒看一次
            if 时钟 is not None and 时钟.忙起 is not None:
                预算剩=时钟.剩余毫秒()/1000
                if 预算剩<=0:
                    raise 钩子超时错误(时钟.毫秒)
                if 预算剩<步:#不要睡过到点
                    步=预算剩
            time.sleep(步)

    @staticmethod
    def 状态槽(插件:object,键:object)->str:
        '$.state 的槽：插件名、空字符、键'
        if not isinstance(插件,str) or not isinstance(键,str):
            raise TypeError('$.state 需要 { plugin, key } 字符串')
        return 插件+'\u0000'+键


class 定时器集:
    '一个模组在一次会话里的定时器。关闭后不再接受新的，并等到已在跑的回调结束'
    def __init__(自身,报告:可调用,属主:str):
        '报告收定时回调的失败'
        自身.报告=报告
        自身.属主=属主
        自身.活动=[]
        自身.取消间隔=[]
        自身.运行=[]
        自身.已关=False
        自身.锁=threading.Lock()

    def 之后(自身,毫秒:int|float,函数:可调用)->dict:
        '到点跑一次。返回带 cancel 的对象'
        if 自身.已关:
            return {'cancel':lambda:None}
        延迟毫秒=毫秒 if 毫秒>0 else 1#排期不接受非正延迟，原 0 秒表示尽快
        槽=[None]#定时器槽；自身.活动按身份共享这个单元，不能换成 nonlocal
        def 到点():
            '到点后跑回调'
            with 自身.锁:
                if 槽 in 自身.活动:
                    自身.活动.remove(槽)
            自身.跑(函数)
        with 自身.锁:
            自身.活动.append(槽)
        取消=线程调度器.排期(延迟毫秒,到点)
        with 自身.锁:
            if 槽 in 自身.活动:
                槽[0]=取消
            else:
                取消()
        def 取消这次():
            '取消这一次'
            内取消=槽[0]
            if 内取消 is not None:
                内取消()
            with 自身.锁:
                if 槽 in 自身.活动:
                    自身.活动.remove(槽)
        return {'cancel':取消这次}

    def 每隔(自身,毫秒:int|float,函数:可调用)->dict:
        '按间隔反复跑。返回带 cancel 的对象'
        if 自身.已关:
            return {'cancel':lambda:None}
        停=threading.Event()
        间隔=0 if 毫秒<0 else 毫秒/1000
        def 循环():
            '每次等到间隔，除非已取消'
            while not 自身.已关 and not 停.wait(间隔):
                if 自身.已关:#关闭发生在等待之后
                    return
                自身.跑(函数)
        线程=threading.Thread(target=循环,daemon=True)
        def 取消():
            '停掉后续间隔'
            停.set()
        with 自身.锁:
            自身.取消间隔.append(取消)
            自身.运行.append(线程)#关闭时等待它退出
        线程.start()
        return {'cancel':取消}

    def 关闭(自身):
        '取消尚未触发的定时器，并等到已在跑的回调结束'
        自身.已关=True
        with 自身.锁:
            定时们=list(自身.活动)
            取消们=list(自身.取消间隔)
            自身.活动.clear()
            自身.取消间隔.clear()
        for 定时 in 定时们:
            内取消=定时[0]
            if 内取消 is not None:
                内取消()
        for 取消 in 取消们:
            取消()
        等过的线程=set()
        while True:#回调里可能又启动回调
            with 自身.锁:
                线程们=[线程 for 线程 in 自身.运行 if 线程 not in 等过的线程]
            if len(线程们)==0:
                break
            for 线程 in 线程们:
                等过的线程.add(线程)
                线程.join()

    def 跑(自身,函数:可调用):
        '在守护线程里跑回调。失败记一行。先登记再启动，关闭才能等得到'
        def 体():
            '跑完后把自己从运行表拿掉'
            try:
                函数()
            except Exception as 错误:
                自身.报告(自身.属主+'：定时回调失败：'+值工具.消息(错误))
            finally:
                with 自身.锁:
                    if 线程 in 自身.运行:
                        自身.运行.remove(线程)
        线程=threading.Thread(target=体,daemon=True)
        with 自身.锁:
            if 自身.已关:#关闭发生在创建之后
                return
            自身.运行.append(线程)
        线程.start()

class 模组引擎:
    '已加载模组，以及两种到达它们的方式：引擎引发，或更早模组的 $ 调用'
    def __init__(自身,选项:dict):
        '选项给出操作表、状态键、预算和诊断'
        自身.选项=选项
        自身.注册表=钩子注册表()
        自身.状态={}
        自身.定时器={}
        自身.下一顺序=0

    def 添加(自身,定义:dict)->dict:
        '跑 register，并把钩子放在此前所有模组的里面'
        for 已有 in 自身.注册表.列出():#同名先拒绝，文案和注册表那条不同
            if 已有['name']==定义['name']:
                raise RuntimeError('模组 "'+定义['name']+'" 没加载：已有同名模组')
        顺序=自身.下一顺序
        自身.下一顺序+=1
        做出=登记模组(定义,顺序)
        自身.注册表.添加(做出['mod'],做出['hooks'])
        return 做出['mod']

    def 发起(自身,事件:str,输入:object,核心:可调用,选项:dict)->object:
        '引擎引发一个事件，外层钩子先跑'
        return 自身.发起已选(事件,自身.注册表.选择(事件),None,输入,核心,选项)

    def 发起已选(自身,事件:str,钩子:list,引发者:dict|None,输入:object,核心:可调用,选项:dict)->object:
        '用调用方已经选好的钩子引发。引发者缺席时来源是引擎'
        来源=引擎来源 if 引发者 is None else {'plugin':引发者['name'],'tier':'user'}
        请求={
            'event':事件,
            'input':输入,
            'core':核心,
            'origin':来源,
            'hooks':钩子,
            'api':lambda 钩子,时钟:自身.接口(钩子['mod'],时钟,选项['binding'],None),
            'budgetMs':自身.选项['budgetMs'],
            'catchBudgetMs':自身.选项['catchBudgetMs'],
            'report':自身.选项['report'],
        }
        if 'validateNext' in 选项 and 选项['validateNext'] is not None:
            请求['validateNext']=选项['validateNext']
        return 派发(请求)

    @重载运算符('()')
    def 调用(自身,模组:dict,操作:str,输入:object,绑定:object,信号:object)->object|None:
        '把一次 $ 调用当成事件，只让更早的模组看见，然后用引擎行为回答'
        def 核心(事件:object)->dict:
            '引擎行为。操作被拒变成 { deny }'
            try:
                return {'value':自身.操作核(操作,事件,{'mod':模组,'binding':绑定,'signal':信号,'engine':自身})}
            except 操作被拒错误 as 拒绝:
                return {'deny':拒绝.原因}
        钩子=[] if 操作=='tool.call' else 自身.注册表.选择(操作,模组)#tool.call 由工具管道引发，这里不再来一次
        结果=派发({
            'event':操作,
            'input':输入,
            'core':核心,
            'origin':{'plugin':模组['name'],'tier':'user'},
            'hooks':钩子,
            'api':lambda 钩子,时钟:自身.接口(钩子['mod'],时钟,绑定,None),
            'budgetMs':自身.选项['budgetMs'],
            'catchBudgetMs':自身.选项['catchBudgetMs'],
            'report':自身.选项['report'],
        })
        if not isinstance(结果,dict) or ('value' not in 结果 and 'deny' not in 结果):
            raise RuntimeError(操作+'：钩子既没返回 { value } 也没返回 { deny }')
        if isinstance(结果.get('deny'),str):
            raise RuntimeError(操作+' 被拒绝：'+结果['deny'])
        return 结果.get('value')

    def 接口(自身,模组:dict,时钟:预算时钟|None,绑定:object,信号:object)->object:
        '为一个模组在一次事件里做出 $'
        return 创建模组接口({
            'mod':模组,
            'clock':时钟,#预算，钩子外为 None
            'invoke':lambda 操作,输入:自身(模组,操作,输入,绑定,信号),
            'timers':自身.定时器集(模组,自身.选项['stateKey'](绑定)),
            'report':自身.选项['report'],
        })

    def 忘记会话(自身,键:str):
        '忘掉一次会话的 $.state，并关掉它的事件启动的定时器'
        if 键 in 自身.状态:
            del 自身.状态[键]
        前缀=键+'\u0000'
        待关=[]
        for 定时键 in list(自身.定时器):
            if 定时键.startswith(前缀):
                待关.append(自身.定时器.pop(定时键))
        for 定时 in 待关:
            定时.关闭()

    def 描述(自身,模组:dict)->str:
        '这个模组的 hooks 行'
        return 自身.注册表.描述(模组)

    def 卸载(自身,名字:str):
        '卸掉钩子并取消定时器'
        自身.注册表.移除(名字)
        后缀='\u0000'+名字
        待关=[]
        for 定时键 in list(自身.定时器):
            if 定时键.endswith(后缀):
                待关.append(自身.定时器.pop(定时键))
        for 定时 in 待关:
            定时.关闭()

    def 丢弃(自身):
        '卸掉全部分组并关掉全部定时器'
        for 模组 in list(自身.注册表.列出()):
            自身.卸载(模组['name'])
        自身.状态.clear()

    def 定时器集(自身,模组:dict,会话键:str)->定时器集:
        '这个模组在这个会话键下的定时器。没有就建'
        定时键=会话键+'\u0000'+模组['name']
        本会话定时器=自身.定时器.get(定时键)
        if 本会话定时器 is None:
            本会话定时器=定时器集(自身.选项['report'],模组['name'])
            自身.定时器[定时键]=本会话定时器
        return 本会话定时器

    def 操作核(自身,操作:str,输入:object,上下文:dict)->object|None:
        '部署提供的行为优先。没有时，引擎自己回答 state 和 clock.now、clock.sleep'
        提供=自身.选项['ops'](操作)
        if 提供 is not None:
            return 提供(输入,上下文)
        字段=值工具.记录(输入)
        #读的时候通知绘制；写入后让订过这块的条带重画
        if 操作=='state.get':
            槽=引擎工具.状态槽(字段.get('plugin'),字段.get('key'))
            键=自身.选项['stateKey'](上下文['binding'])
            读到=自身.选项.get('onStateRead')
            if 读到 is not None:
                读到(键,槽)
            表=自身.状态.get(键)
            值=None if 表 is None or 槽 not in 表 else 表[槽]
            return {'value':值}#带 value 键，即使值是 None
        if 操作=='state.set':
            槽=引擎工具.状态槽(字段.get('plugin'),字段.get('key'))
            键=自身.选项['stateKey'](上下文['binding'])
            表=自身.状态.get(键)
            if 表 is None:
                表={}
                自身.状态[键]=表
            表[槽]=字段.get('value')
            写到=自身.选项.get('onStateWritten')
            if 写到 is not None:
                写到(键,槽)
            return None
        if 操作=='clock.now':
            return 当前毫秒()
        if 操作=='clock.sleep':
            毫秒=字段.get('ms')
            if not 是否有限数(毫秒) or 毫秒<0:#必须是非负有限数
                raise TypeError('$.clock.sleep 需要非负的毫秒数')
            引擎工具.睡眠除非(毫秒)
            return None
        raise RuntimeError('没有 '+操作+' 的实现')
