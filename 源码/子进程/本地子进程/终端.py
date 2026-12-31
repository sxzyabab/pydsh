from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from collections.abc import Callable as 可调用
lazy import signal,time
lazy from threading import (
    Event as 同步事件,
    Lock as 互斥锁,
    Thread as 线程,
)
lazy from .异常 import 本地子进程错误
lazy from .命令活动 import 命令活动观测
lazy from ..子进程.类型 import 前台组,终端活动,退出事实 as 退出事实类
if 仅类型检查:
    from .命令活动 import 命令活动

__all__=('贯通流','本地终端句柄','本地子进程错误')

def 延迟(毫秒:int|float):
    '阻塞睡指定毫秒'
    time.sleep(max(毫秒,0)/1000.0)

def 信号名(编号:object)->str|None:
    '把退出回调里的信号编号收成信号名；未死于信号则 None'
    if 编号 is None or 编号==0:
        return None
    for 公开名 in dir(signal):
        if not 公开名.startswith('SIG') or 公开名.startswith('SIG_'):
            continue
        if getattr(signal,公开名)==编号:
            return 公开名
    return None

class 贯通流:
    '对齐 PassThrough 的 data/end/error/drain'
    def __init__(自身):
        '构造尚未结束的贯通流'
        自身.块列表=[]
        自身.已结束=False
        自身.监听表={}
        自身.高水位=65536
        自身.缓冲字节=0

    def 监听(自身,事件:str,回调:可调用):
        '登记持续监听。事件名是 data/end/error/drain'
        if 事件 not in 自身.监听表:
            自身.监听表[事件]=[]
        自身.监听表[事件].append(回调)

    def 一次(自身,事件:str,回调:可调用):
        '只听一次，触发后自动摘掉'
        def 包装(*位置参数:object):
            '触发后自摘再转发'
            自身.取消监听(事件,包装)
            回调(*位置参数)
        自身.监听(事件,包装)

    def 取消监听(自身,事件:str,回调:可调用):
        '摘掉一次监听；未挂过则忽略'
        if 事件 not in 自身.监听表:
            return
        try:
            自身.监听表[事件].remove(回调)
        except ValueError:
            return

    def 派发(自身,事件:str,*位置参数:object):
        '派发给当前监听者的副本，避免回调里改表'
        列表=自身.监听表[事件] if 事件 in 自身.监听表 else []
        for 回调 in list(列表):
            回调(*位置参数)

    def 写入(自身,数据:object)->bool:
        '写入用户可见字节；已结束后为空操作；超高水位返回 False'
        if 自身.已结束:
            return False
        if isinstance(数据,str):
            数据=数据.encode('utf-8')
        elif not isinstance(数据,bytes):
            数据=bytes(数据)
        自身.块列表.append(数据)
        自身.缓冲字节+=len(数据)
        自身.派发('data',数据)
        return True#同步消费面不模拟背压

    def 排空(自身):
        '清空已缓冲字节并派发 drain'
        自身.缓冲字节=0
        自身.派发('drain')

    def 结束(自身):
        '关掉用户可见流并派发 end'
        if 自身.已结束:
            return
        自身.已结束=True
        自身.派发('end')
        自身.派发('close')#对齐 close

class 本地终端句柄:
    '终止和关闭都等到进程自己退出。done 关上才可读退出事实'
    def __init__(自身,终端:object,检查器:object,宽限毫秒:int,平台:str|None=None,托管所有者:object=None,结算托管结局:可调用|None=None,命令活动:命令活动|None=None,静止回调:可调用|None=None,观察命令解释器退出:bool=False):
        '用已启动的会话、平台检查器与宽限构造句柄'
        #记下会话、输出和退出门
        import sys as 系统
        自身.终端=终端
        自身.检查器=检查器
        自身.宽限毫秒=宽限毫秒
        自身.平台=平台 if 平台 is not None else ('win32' if 系统.platform=='win32' else 系统.platform)
        自身.托管所有者=托管所有者
        自身.结算托管结局=结算托管结局
        自身.命令活动=命令活动
        自身.静止回调=静止回调
        自身.观察命令解释器退出=观察命令解释器退出
        自身.进程号=终端.进程号
        自身.是伪终端=终端.是伪终端
        自身.输出=贯通流()
        自身.完成=同步事件()
        自身.退出事实=[None]#第 0 项是退出码和信号
        自身.退出错误=None
        自身.退出事件=同步事件()
        自身.已静止=False
        自身.托管范围已空=False
        自身.托管所有者已清理=False
        自身.输出已暂停=False
        自身.活动键=''
        自身.活动修订=0
        自身.拆除锁=互斥锁()
        自身.拆除完成=None
        自身.拆除错误槽=None#这次拆除的错误，失败后清掉以允许重试
        自身.跟踪子孙=[]
        自身.根身份=None
        #启动时钉住根身份；进程表读失败就留空
        try:
            for 成员 in 检查器.快照().树(自身.进程号):
                if 成员.pid==自身.进程号:
                    自身.根身份=成员
                    break
        except Exception:
            自身.根身份=None
        #背压监听、退出结算，以及后台读和等退出
        def 恢复写出():
            '背压解除后允许再记暂停'
            if not 自身.输出已暂停:
                return
            自身.输出已暂停=False
        自身.输出.监听('drain',恢复写出)
        def 卸恢复写出():
            '输出流关闭后卸掉 drain 监听'
            自身.输出.取消监听('drain',恢复写出)
        自身.输出.一次('close',卸恢复写出)
        def 在数据时(数据:object):
            '把读到的字节写入用户可见流；背压则记下暂停'
            if isinstance(数据,bytes):
                写出=自身.输出.写入(数据)
            else:
                写出=自身.输出.写入(数据.encode('utf-8'))
            if (not 写出) and 自身.拆除完成 is None and (not 自身.输出已暂停):#没有进行中或已成功的拆除才记背压
                自身.输出已暂停=True
        def 在退出时(退出事实:object):
            '只收一次退出；关流、记下结局再广播'
            if 自身.退出事件.is_set():
                return
            自身.退出事件.set()
            if 自身.托管所有者 is not None and 自身.观察命令解释器退出:
                def 等范围空():
                    '范围退出后才授权空闲。观察失败不授权'
                    try:
                        自身.托管所有者.等待退出()
                    except Exception:#观察失败不得授权空闲回收
                        return
                    自身.托管范围已空=True
                范围线程=线程(target=等范围空,daemon=True)#不挡住退出回调
                范围线程.start()
            自身.输出.结束()
            原始=退出事实
            if type(原始) is dict:
                原始=退出事实类.从原始(原始)
            退出码=原始.退出码
            退出信号=原始.信号
            结局=退出事实类(退出码 if 退出信号 is None or 退出信号==0 else None,信号名(退出信号) if type(退出信号) is int else 退出信号)
            try:
                if 自身.结算托管结局 is not None:
                    结局=自身.结算托管结局(结局)
                自身.退出事实[0]=结局
            except Exception as 错误:
                自身.退出错误=错误#留给等 done 的调用方
            自身.完成.set()#无论成败都唤醒等待者
        自身.停止读=同步事件()
        def 读输出():
            '读到空或停止就结束，结束时归还终端描述符'
            try:
                while not 自身.停止读.is_set():
                    数据块=终端.读取()
                    if not 数据块 or 自身.停止读.is_set():
                        break
                    在数据时(数据块)
            finally:
                终端.关闭()
        def 等退出():
            '进程结束后结算一次'
            在退出时(终端.等待结束())
        读线程=线程(target=读输出,daemon=True)
        读线程.start()
        退线程=线程(target=等退出,daemon=True)
        退线程.start()

    @property
    def 运行中(自身)->bool:
        '顶层退出是否尚未到达'
        return not 自身.退出事件.is_set()

    def 写入(自身,数据:object):
        '往会话写用户输入；已退出则拒绝。写出是同步的'
        if 自身.退出事件.is_set():
            raise 本地子进程错误('终端进程已经退出')
        if 自身.命令活动 is not None:
            自身.命令活动.失效()
        自身.终端.写入(数据)
        return None#对齐 void

    def 调整尺寸(自身,列数:int,行数:int):
        '改终端尺寸并通知前台应用；已退出或没有伪终端则拒绝'
        if 自身.退出事件.is_set():
            raise 本地子进程错误('终端进程已经退出')
        if not 自身.是伪终端:
            raise 本地子进程错误('调整终端大小需要 pty')
        自身.终端.调整尺寸(列数,行数)
        return None#对齐 void

    def 检查前台(自身)->前台组|None:
        '读前台进程组快照；无法解析则 None。本地检查是同步的'
        自身.子孙列表(自身.检查器.快照())#顺带刷新已收养子孙
        进程组号=自身.检查器.前台进程组(自身.进程号)
        if 进程组号 is None:
            return None
        return 前台组(进程组号,自身.检查器.是否在等标准输入(进程组号,自身.进程号))

    def 检查活动(自身)->终端活动:
        '观测命令活动，不解释输出；返回 state 与 revision'
        状态='idle' if 自身.已静止 else 'unknown'
        修订=0
        if not 自身.已静止:
            try:
                #同一次快照里取壳活动、子孙和根身份
                if 自身.命令活动 is not None:
                    shell观测=自身.命令活动.检查(自身.进程号)
                else:
                    shell观测=命令活动观测('unknown',0)
                修订=shell观测.修订
                观察=自身.检查器.快照()
                子孙=自身.子孙列表(观察)
                根条目=None
                for 成员 in 观察.树(自身.进程号):
                    if 成员.pid==自身.进程号:
                        根条目=成员
                        break
                #范围已空、有子孙、Linux 回落会话、前台是否仍是原 shell
                if 自身.退出事件.is_set() and 自身.托管范围已空:
                    状态='idle'
                elif len(子孙)>0:
                    状态='busy'
                elif 自身.退出事件.is_set() and 自身.托管所有者 is None and 自身.平台=='linux' and 观察.complete is True and 根条目 is None:
                    状态='busy' if any(观察.存活(成员) for 成员 in 观察.会话(自身.进程号)) else 'idle'
                elif 观察.complete is True and 根条目 is not None and 自身.根身份 is not None and 根条目.started==自身.根身份.started:
                    前台=自身.检查器.前台进程组(自身.进程号)
                    if 前台 is None:
                        状态='unknown'
                    elif 前台==自身.进程号:
                        状态=shell观测.状态
                    else:
                        状态='busy'
                    #托管范围再用任务数把空闲收成未知或忙
                    if 状态=='idle' and 自身.托管所有者 is not None:
                        查任务=getattr(自身.托管所有者,'检查任务数',None)
                        任务=查任务() if 查任务 is not None else None
                        if 任务 is None or 任务<1:
                            状态='unknown'
                        elif 任务==1:
                            状态='idle'
                        else:
                            状态='busy'
            except Exception:
                状态='unknown'
        #观测键变了才推进修订
        活动键文本=str(修订)+':'+状态
        if 活动键文本!=自身.活动键:
            自身.活动键=活动键文本
            自身.活动修订+=1
        return 终端活动(状态,自身.活动修订)

    def 发信号前台(自身,信号:object):
        'SIGINT SIGTERM SIGKILL SIGTSTP SIGHUP不投'
        return

    def 终止(自身):
        '阻塞到一次拆除完成。成功过的拆除再次调用立即返回。进行中则等到这次结束。失败则抛出，并允许重试。不向还在跑的进程发信号'
        #已有拆除就跟上；否则本线程负责
        with 自身.拆除锁:
            if 自身.拆除完成 is not None:
                完成=自身.拆除完成
                错误槽=自身.拆除错误槽
                负责=False
            else:
                if 自身.输出已暂停:
                    自身.输出已暂停=False
                完成=同步事件()
                错误槽=[None]#失败写在第 0 项；自身.拆除错误槽按身份共享这个列表，不能换成 nonlocal
                自身.拆除完成=完成
                自身.拆除错误槽=错误槽
                负责=True
        #跟随者只等这次结束，失败则原样抛出
        if not 负责:
            完成.wait()
            if 错误槽[0] is not None:
                raise 错误槽[0]
            return
        #负责者等会话自己退出，再拆活动和回调；失败则清槽允许重试
        try:
            自身.关闭一次()
            自身.已静止=True
            if 自身.命令活动 is not None:
                自身.命令活动.拆除()
            if 自身.静止回调 is not None:
                自身.静止回调()
        except BaseException as 错误:
            错误槽[0]=错误
            完成.set()
            with 自身.拆除锁:
                if 自身.拆除完成 is 完成:
                    自身.拆除完成=None
                    自身.拆除错误槽=None
            raise
        完成.set()

    def 为宿主退出终止(自身):
        '宿主退出时阻塞到会话自己退出，不发 SIGKILL'
        自身.终止()

    def 仍活(自身,成员列表:list,观察:object=None)->list:
        '按精确身份探活'
        if 观察 is None:
            观察=自身.检查器.快照()
        return [成员 for 成员 in 成员列表 if 观察.存活(成员)]

    def 子孙列表(自身,观察:object=None)->list:
        '仅当数字根 pid 仍可证明携带已 spawn shell 的启动身份时，才收养新扫到的成员'
        if 观察 is None:
            观察=自身.检查器.快照()
        进程树=观察.树(自身.进程号)
        根条目=None
        for 成员 in 进程树:
            if 成员.pid==自身.进程号:
                根条目=成员
                break
        根已核=自身.根身份 is not None and 根条目 is not None and 根条目.started==自身.根身份.started
        组列表=[自身.跟踪子孙]
        if 根已核:
            组列表.append(进程树)
            组列表.append(观察.会话(自身.进程号))
        并集=自身.并集成员(*组列表)
        自身.跟踪子孙=自身.仍活([成员 for 成员 in 并集 if 成员.pid!=自身.进程号],观察)
        return 自身.跟踪子孙

    def 并集成员(自身,*组列表:object)->list:
        '按 pid+started 去重并集'
        成员列表=[]
        见过的身份=set()
        for 成员组 in 组列表:
            for 成员 in 成员组:
                身份键=str(成员.pid)+':'+str(成员.started)
                if 身份键 in 见过的身份:
                    continue
                见过的身份.add(身份键)
                成员列表.append(成员)
        return 成员列表

    def 关闭一次(自身):
        '阻塞到会话自己退出后停止再读。失败则抛出。不向还在跑的进程发信号'
        if 自身.托管所有者 is not None:
            try:
                自身.关闭托管范围(自身.托管所有者)
                自身.停止读.set()
                自身.终端.关闭()
            finally:#结局成败都要清所有者
                def 清所有者():
                    '等退出事实写下后释放所有者私有物'
                    自身.完成.wait()
                    自身.清理托管所有者(自身.托管所有者)
                清理线程=线程(target=清所有者,daemon=True)#不挡住这次拆除
                清理线程.start()
            return
        while not 自身.退出事件.is_set():
            自身.子孙列表()
            自身.若已走则结算退出()#Windows 可能缺退出结算
            if not 自身.退出事件.is_set():
                自身.退出事件.wait(0.025)
        while len(自身.仍活(自身.子孙列表()))>0:
            延迟(25)
        自身.停止读.set()
        自身.终端.关闭()

    def 清理托管所有者(自身,所有者:object):
        '只清一次'
        if 自身.托管所有者已清理:
            return
        自身.托管所有者已清理=True
        清理=getattr(所有者,'清理',None)
        if 清理 is not None:
            清理()

    def 关闭托管范围(自身,所有者:object):
        '阻塞到范围自己变空且壳自己退出。不发信号'
        所有者.等待退出()
        自身.退出事件.wait()

    def 若已走则结算退出(自身):
        '外部结束后，等待结束尚未把退出记下来时补一次'
        if 自身.平台!='win32':
            return
        if 自身.退出事件.is_set():
            return
        if 自身.根身份 is not None and 自身.检查器.是否存活(自身.根身份):
            return
        自身.退出事件.set()
        自身.输出.结束()
        自身.退出事实[0]=退出事实类(None,None)
        自身.完成.set()
