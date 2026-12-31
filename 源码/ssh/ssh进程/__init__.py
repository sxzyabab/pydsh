from __future__ import annotations
lazy import sys,threading,time,queue,base64
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ...依赖.工具 import 聚合错误
lazy from ...子进程.子进程 import (
    子进程运行时,句柄,前台组,退出事实,收集模式,一次读取,收集输出集合,终端环境,终端活动,
    可执行未找到错误,
)
lazy from ...子进程.本地子进程 import 输出收集器
lazy from ..ssh import 流面,流关闭工具,线模式工具
lazy from ..ssh import (
    前台模式,
    终端活动模式,
    流端点模式,
)
lazy from ..ssh import ssh请求对等
lazy from ..ssh import ssh错误,远端可执行文件未找到
lazy from . import 异常
lazy from .异常 import 远端清理错误
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...子进程.子进程 import 启动规格,终端启动规格,进程环境
    from ..ssh import ssh连接

__all__=['远端清理错误','ssh进程插件']

class 远端进程模式工具:
    '远端进程请求的环境墓碑与空应答'

    @staticmethod
    def 环境墓碑(环境:dict|None)->dict|None:
        '缺席则缺席；值 None 变 JSON null'
        if 环境 is None:
            return None
        return {环境键:(None if 环境值 is None else 环境值) for 环境键,环境值 in 环境.items()}

    @staticmethod
    def 空模式(待验:object)->object:
        '空或空对象'
        if 待验 is None:
            return None
        if isinstance(待验,dict) and len(待验)==0:
            return 待验
        raise ssh错误('需要 null')

def 布尔模式(待验:object)->bool:
    '布尔'
    if not isinstance(待验,bool):
        raise ssh错误('需要布尔值')
    return 待验

class 收集状态:
    '一路远端收集在本地的基址、总量与是否已封'
    def __init__(自身,收集器:输出收集器):
        '从空收集开始'
        自身.收集器=收集器
        自身.基址=0
        自身.总量=0
        自身.已封=False


class 进程号应答:
    'process.start 交回的正进程号'
    def __init__(自身,进程号:int):
        '记下进程号'
        自身.进程号=进程号


class 贯通管道(流面):
    'stdin/输出在 SSH 分配完成前先落入此缓冲。读空后永久返回空'
    def __init__(自身):
        '空队列'
        流面.__init__(自身)
        自身._队列=queue.Queue()
        自身._结束=None
        自身.已毁=False
        自身.读已结束=False

    def 写(自身,字节:bytes)->bool:
        '入队'
        if 自身.已毁:
            return False
        自身._队列.put(字节)
        自身.派发('data',字节)
        return True

    def 读(自身,大小:int=65536)->bytes:
        '出队；结束则空'
        队列项=自身._队列.get()
        if 队列项 is None:
            自身.读已结束=True
            自身._队列.put(自身._结束)#哨兵放回，后面的读者也读到结束
            return b''
        return 队列项

    def 结束写(自身):
        '写入结束哨兵'
        自身._队列.put(自身._结束)
        自身.派发('end')

    def 转发到(自身,目标:流面,结束后半关:bool=True)->流面:
        '后台读自身写目标。默认不半关目标'
        流面.转发到(自身,目标,结束后半关=False)
        return 目标

    def 销毁(自身,错误:object=None):
        '标记毁并通知'
        if 自身.已毁:
            return
        自身.已毁=True
        自身._队列.put(自身._结束)
        if 错误 is not None:
            自身.报错并关(错误)
        else:
            自身.通知关闭()

    def __iter__(自身):
        '产出块直到结束'
        while True:
            数据块=自身.读()
            if not 数据块:
                return
            yield 数据块

class 远端进程(句柄):
    'stdin 与 control 在 SSH 分配期间仍可写'
    def __init__(自身,ssh:ssh连接,规格:启动规格):
        '按 stdio 打开贯通管并开始分配'
        自身.ssh=ssh
        自身.规格=规格
        #分配完成前，标准流先落进贯通管道
        自身.inbound=贯通管道()
        自身.out=贯通管道()
        自身.err=贯通管道()
        自身.toControl=贯通管道()
        自身.fromControl=贯通管道()
        自身.标准输入=自身.inbound if 规格.标准流.标准输入=='pipe' else None
        自身.标准输出=自身.out if 规格.标准流.标准输出=='pipe' else None
        自身.标准错误=自身.err if 规格.标准流.标准错误=='pipe' else None
        自身.控制=None if 规格.标准流.控制 is None else 自身.toControl#control 是 fd 7，写入只走 toControl
        自身.id=None
        自身.套接字表=[]
        自身._静止=False
        自身._已提交=False
        自身.spills={}
        自身.更新收集={}
        def 忽略流错误(错误:object=None)->object:
            '流错误由完成观察统一处理，这里只让流有错误监听'
            return None
        for 贯通流 in (自身.inbound,自身.out,自身.err,自身.toControl,自身.fromControl):
            贯通流.登记监听('error',忽略流错误)
        def 收集(流名:str,贯通流:贯通管道,模式:object)->object:
            'pipe 不收集；inherit 写宿主；对象则有界尾'
            #pipe 和 inherit 不留读取器
            if 模式=='pipe':
                return None
            if 模式=='inherit':
                目标=sys.stdout.buffer if 流名=='stdout' else sys.stderr.buffer#贯通管道只产出字节
                def 转到宿主(贯通流:贯通管道=贯通流,缓冲:object=目标):
                    '把贯通管道的字节写到宿主标准流'
                    while True:
                        数据块=贯通流.读()
                        if not 数据块:
                            return
                        缓冲.write(数据块)
                threading.Thread(target=转到宿主,daemon=True).start()
                return None
            收集箱=收集状态(输出收集器(模式.最大字节,None,流名,''))
            def 更新(快照:object,最终:bool):
                '校验坐标后重建收集器'
                字节=base64.b64decode(快照.尾)
                if len(字节)>模式.最大字节 or 快照.总字节<len(字节):
                    raise ssh错误('SSH 助手返回了无效的已收集输出坐标')
                if 收集箱.已封:
                    return
                if 快照.总字节<收集箱.总量:
                    raise ssh错误('SSH 助手回退了已收集的输出')
                收集箱.已封=最终
                收集箱.收集器=输出收集器(模式.最大字节,None,流名,'')
                收集箱.收集器 << 字节
                收集箱.基址=快照.总字节-len(字节)
                收集箱.总量=快照.总字节
            自身.更新收集[流名]=更新
            class 读取器:
                '把远端坐标映射回本地读取器'
                def 自偏移读取(读自身,偏移:int)->一次读取:
                    '加基址，带 spill'
                    快照=收集箱.收集器.自偏移读取(偏移-收集箱.基址)
                    溢出路径=自身.spills[流名] if 流名 in 自身.spills else 快照.溢出路径
                    return 一次读取(快照.文本,快照.下一偏移+收集箱.基址,快照.有损,溢出路径)
            return 读取器()
        标准输出收集=收集('stdout',自身.out,规格.标准流.标准输出)
        标准错误收集=收集('stderr',自身.err,规格.标准流.标准错误)
        自身.收集=收集输出集合(标准输出收集,标准错误收集)
        自身._启动门=threading.Event()
        自身._启动错误=None
        自身.完成=threading.Event()
        自身.完成错误=None
        自身.退出事实=[None]
        自身.流关闭=threading.Event()
        #分配放到后台，句柄先交出去
        threading.Thread(target=自身._跑启动,daemon=True).start()
    def _跑启动(自身):
        '启动失败则写下完成错误，不发终止，不关套接字。成功后请求 process.done，排空，写下退出事实'
        try:
            自身._启动()
        except Exception as 错误:
            自身._启动错误=错误
            自身.流关闭.set()#这次没有流可等
            自身.完成错误=错误
            自身.完成.set()
            return
        finally:
            自身._启动门.set()
        threading.Thread(target=自身._等套接字关闭,daemon=True).start()
        try:
            结果=自身.ssh.请求('process.done',{'id':自身.id},线模式工具.完成模式,等待=True)
            自身._排空输出()
            自身.spills=结果.溢出
            for 流名 in ('stdout','stderr'):
                快照=结果.收集[流名] if 流名 in 结果.收集 else None
                更新=自身.更新收集.get(流名)
                if (快照 is None)!=(更新 is None):
                    raise ssh错误('SSH 助手返回了不匹配的输出收集模式')
                if 快照 is not None:
                    更新(快照,True)
            自身.退出事实[0]=退出事实(结果.结局.退出码,结果.结局.信号)
        except Exception as 错误:
            自身.完成错误=错误
        finally:
            自身.完成.set()

    def _等套接字关闭(自身):
        '每个已连接套接字的 close 到了才置位 流关闭'
        流关闭工具.等待流关闭(自身.套接字表)
        自身.流关闭.set()

    def _启动(自身):
        '连上数据流并确认 process.start。失败直接抛出，不发终止，不关套接字'
        参数=自身.规格.转字典()
        参数['env']=远端进程模式工具.环境墓碑(None if 自身.规格.环境 is None else 自身.规格.环境.转字典())
        #prepare 之后按流名接上套接字，再确认 start
        准备结果=自身.ssh.请求('process.prepare',参数,线模式工具.解析准备结果)
        自身.id=准备结果.标识
        名列表=list(准备结果.流表.keys())
        套接字列表=[自身.ssh.连接流(准备结果.流表[流名]) for 流名 in 名列表]
        自身.套接字表=list(套接字列表)
        for 流名,套接字对象 in zip(名列表,套接字列表):
            if 流名=='stdout' or 流名=='stderr':
                模式=自身.规格.标准流.标准输出 if 流名=='stdout' else 自身.规格.标准流.标准错误
                if type(模式) is 收集模式:
                    def 处理快照(方法:str,原始:object,流名:str=流名)->object:
                        '只承认 snapshot。校验失败则抛出'
                        if 方法!='snapshot':
                            raise ssh错误('意外的 SSH 输出流操作')
                        自身.更新收集[流名](线模式工具.输出快照模式(原始),False)
                        return None
                    ssh请求对等(套接字对象,套接字对象,线模式工具.输出快照帧上限(模式.最大字节),1,处理快照)
                else:
                    套接字对象.结束写()
                    输出=自身.out if 流名=='stdout' else 自身.err
                    套接字对象.转发到(输出)
            if 流名=='stdin':
                自身.inbound.转发到(套接字对象,False)
            if 流名=='control':
                自身.toControl.转发到(套接字对象,False)
                套接字对象.转发到(自身.fromControl)
        自身.ssh.请求('process.start',{'id':自身.id},远端进程模式工具.空模式)
        自身._已提交=True

    def 终止(自身):
        '调用线程等到进程自己结束。不发终止，不关套接字，不拆连接'
        if 自身._静止:
            return
        自身._观察退出()

    def 等待退出(自身,信号:object=None)->bool:
        '返回进程范围是否已空'
        if 自身._静止:
            return True
        return 自身._观察退出()

    def _观察退出(自身)->bool:
        '返回范围是否已空。启动失败则范围里没有进程'
        自身._启动门.wait()
        if 自身._启动错误 is not None:
            自身._静止=True
            return True
        范围已空=自身.ssh.请求('process.wait',{'id':自身.id},布尔模式,等待=True)
        if 范围已空:
            自身._静止=True
        return 范围已空

    def _排空输出(自身):
        '收集模式不等管道 EOF。管道全部结束或宽限到期后返回'
        输出等待=[]
        for 流名 in ('stdout','stderr'):
            模式=自身.规格.标准流.标准输出 if 流名=='stdout' else 自身.规格.标准流.标准错误
            if type(模式) is 收集模式:
                continue
            贯通流=自身.out if 流名=='stdout' else 自身.err
            if 贯通流.读已结束 or 贯通流.已毁:
                continue
            结束门=threading.Event()
            def 流结束(*参数:object,结束门:object=结束门,贯通流:贯通管道=贯通流):
                '首个事件到达：摘掉全部监听'
                for 事件 in ('end','close','error'):
                    贯通流.摘监听(事件,流结束)
                结束门.set()
            for 事件 in ('end','close','error'):
                贯通流.登记监听(事件,流结束)
            输出等待.append(结束门)
        if len(输出等待)==0:
            return
        截止时刻=time.monotonic()+自身.规格.宽限毫秒/1000.0
        while time.monotonic()<截止时刻:
            if all(结束门.is_set() for 结束门 in 输出等待):
                return
            time.sleep(0.05)

@dataclass
class 远端终端句柄:
    '与本地终端句柄形状一致：进程号、输出流、完成门、退出事实[0] 与请求方法'
    进程号:int
    输出:流面
    完成:threading.Event
    远端通道:object
    标识:str
    退出事实:list
    完成错误:Exception|None=None

    def 终止(自身):
        '调用线程等到终端自己结束。不发终止，不关套接字'
        自身.完成.wait()
        if 自身.完成错误 is not None:
            raise 自身.完成错误

    def 调整尺寸(自身,列数:int,行数:int)->object:
        '远端尺寸'
        return 自身.远端通道.请求('terminal.resize',{'id':自身.标识,'cols':列数,'rows':行数},远端进程模式工具.空模式)

    def 写入(自身,数据:object)->object:
        '原始输入'
        return 自身.远端通道.请求('terminal.write',{'id':自身.标识,'value':数据},远端进程模式工具.空模式)

    def 检查前台(自身)->前台组|None:
        '可空前台'
        原始=自身.远端通道.请求('terminal.inspect',{'id':自身.标识},前台模式)
        if 原始 is None:
            return None
        return 前台组(原始.进程组号,原始.等待输入)

    def 检查活动(自身)->终端活动:
        'shell 活动'
        原始=自身.远端通道.请求('terminal.activity',{'id':自身.标识},终端活动模式)
        return 终端活动(原始.状态,原始.修订)

class ssh进程插件(子进程运行时):
    '远端辅助选择 POSIX 进程归属'
    依赖=['ssh']
    def __init__(自身,上下文:上下文):
        '登记拆除'
        super().__init__(上下文)
        自身.存活=set()
        自身.终端表=set()
        自身.终端分配=[]
        #拆除只等进程自己结束，失败收成一条聚合错误
        def 拆除效果()->可调用:
            '等全部自己结束'
            def 清理():
                '等进程自己结束。不发终止，不关套接字。任一等待失败则聚合抛出'
                失败=[]
                进行中=list(自身.终端分配)
                for 远端进程句柄 in list(自身.存活):
                    try:
                        远端进程句柄.等待退出()
                    except Exception as 错误:
                        失败.append(错误)
                for 结果盒 in 进行中:
                    结果盒['门'].wait()
                for 远端进程句柄 in list(自身.终端表):
                    try:
                        远端进程句柄.完成.wait()
                        if 远端进程句柄.完成错误 is not None:
                            raise 远端进程句柄.完成错误
                    except Exception as 错误:
                        失败.append(错误)
                if len(失败)>0:
                    raise 聚合错误(失败,'无法确认 SSH 进程清理')
            return 清理
        上下文.副作用(拆除效果,'ssh.subprocess')

    def 解析可执行文件(自身,命令:str,环境:进程环境|None=None,信号:object=None)->str:
        '返回远端路径。未命中提升为可执行未找到错误'
        def 转换未找到(错误:object):
            '带码的远端错误里，未找到提升为可执行未找到错误，其余原样抛出'
            if isinstance(错误,远端可执行文件未找到):
                raise 可执行未找到错误(str(错误),错误)
            raise 错误
        try:
            环境字典=None if 环境 is None else 环境.转字典()
            return 自身.所属上下文.ssh.请求('executable',{'command':命令,'env':环境字典},线模式工具.远端路径)
        except Exception as 错误:
            转换未找到(错误)

    def 终端环境(自身,信号:object=None)->终端环境:
        'platform 与可选 defaultShell'
        def 环境模式(待验:object)->终端环境:
            'posix/windows'
            if not isinstance(待验,dict) or 待验.get('platform') not in ('posix','windows'):
                raise ssh错误('需要终端环境')
            默认=待验['defaultShell'] if 'defaultShell' in 待验 else None
            return 终端环境(待验['platform'],默认)
        return 自身.所属上下文.ssh.请求('terminal.environment',{},环境模式)

    def 启动(自身,规格:启动规格)->远端进程:
        '立即返回句柄'
        远端进程句柄=远端进程(自身.所属上下文.ssh,规格)
        自身.存活.add(远端进程句柄)
        def 监视句柄(句柄:远端进程=远端进程句柄):
            '退出、静止、流关闭之后（或其中任一步失败）不再登记为存活'
            try:
                句柄.完成.wait()
                if 句柄.完成错误 is None:
                    句柄.等待退出()
                    句柄.流关闭.wait()
            finally:
                自身.存活.discard(句柄)
        threading.Thread(target=监视句柄,daemon=True).start()
        return 远端进程句柄

    def 启动终端(自身,规格:终端启动规格)->远端终端句柄:
        '返回终端句柄。分配失败直接抛出，不发终止，不关套接字'
        结果盒={'门':threading.Event(),'错误':None}
        自身.终端分配.append(结果盒)
        try:
            return 自身._创建终端(规格)
        except Exception as 错误:
            结果盒['错误']=错误
            raise
        finally:
            结果盒['门'].set()
            if 结果盒 in 自身.终端分配:
                自身.终端分配.remove(结果盒)

    def _创建终端(自身,规格:终端启动规格)->远端终端句柄:
        '返回终端句柄。连接或启动失败直接抛出，不发终止，不关套接字'
        ssh=自身.所属上下文.ssh
        #准备失败不用清理；连上之后半关写并转出输出
        准备结果=ssh.请求('process.prepare',{
            'argv':list(规格.参数),
            'cwd':规格.工作目录,
            'env':远端进程模式工具.环境墓碑(None if 规格.环境 is None else 规格.环境.转字典()),
            'graceMs':规格.宽限毫秒,
            'terminal':{'rows':规格.行数,'cols':规格.列数,'terminalType':规格.终端类型,'shellActivity':规格.观测命令活动},
        },线模式工具.解析准备结果)
        标识=准备结果.标识
        套接字对象=ssh.连接流(准备结果.流表['terminal'])
        套接字对象.结束写()
        输出=贯通管道()
        套接字对象.转发到(输出)
        def 正pid(待验:object)->进程号应答:
            '正整数 pid'
            if not isinstance(待验,dict) or 'pid' not in 待验 or not isinstance(待验['pid'],int) or isinstance(待验['pid'],bool) or 待验['pid']<=0:#布尔不是 pid
                raise ssh错误('需要正的 pid')
            return 进程号应答(待验['pid'])
        启动值=ssh.请求('process.start',{'id':标识},正pid)
        远端进程句柄=远端终端句柄(进程号=启动值.进程号,输出=输出,完成=threading.Event(),远端通道=ssh,标识=标识,退出事实=[None])#退出事实按列表身份共享，不能换成 nonlocal
        def 观察完成():
            '请求 process.done，写下退出事实'
            try:
                完成结果=ssh.请求('process.done',{'id':标识},线模式工具.完成模式,等待=True)
                远端进程句柄.退出事实[0]=退出事实(完成结果.结局.退出码,完成结果.结局.信号)
            except Exception as 错误:
                远端进程句柄.完成错误=错误
            finally:
                远端进程句柄.完成.set()
        threading.Thread(target=观察完成,daemon=True).start()
        自身.终端表.add(远端进程句柄)
        return 远端进程句柄

default=ssh进程插件
