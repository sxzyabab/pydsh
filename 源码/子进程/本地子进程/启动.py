from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import math,os,signal,socket,subprocess as 子进程库,time
lazy from types import SimpleNamespace as 简易空间
lazy from threading import Event as 同步事件,Lock as 互斥锁,Thread as 线程
lazy from ...工具.线程调度 import 线程调度器
lazy from subprocess import Popen,DEVNULL,PIPE
lazy from ...工具.超时 import 定时器延迟上限毫秒
lazy from ..子进程 import 父环境工具
lazy from ..子进程 import 子进程控制描述符
lazy from ..子进程.类型 import 进程环境,收集模式,标准输入批,退出事实,收集输出集合
lazy from .进程检查 import 组内有活成员,节点平台工具
lazy from .异常 import 本地子进程错误
lazy from .输出 import 输出收集器,受管进程绑定工具
lazy from .控制派生 import 控制派生工具
if 仅类型检查:
    from ..子进程 import 启动规格

__all__=('子环境工具','输出收集器','启动子进程','受管进程绑定工具','受管句柄工具')

class 子环境工具:
    '按目标平台语义叠调用方环境到擦洗后的父基线'

    @staticmethod
    def 子环境(额外:进程环境|None=None)->进程环境:
        '显式调用方条目按目标平台的环境键语义覆盖清洗后的父基线。字符串有意恢复或覆盖一条；显式 None 墓碑则删掉一条普通环境条目'
        环境=父环境工具.擦洗父环境()
        基线=list(环境.项)
        if 额外 is None:
            return 进程环境(tuple(基线))
        额外项=额外.项 if type(额外) is 进程环境 else None
        if 额外项 is None:
            raise 本地子进程错误('子环境的额外条目必须是进程环境')
        if 节点平台工具.节点平台()!='win32':
            表={}
            for 环境键,环境值 in 基线:
                表[环境键]=环境值
            for 环境键,环境值 in 额外项:
                if 环境值 is None:
                    if 环境键 in 表:
                        del 表[环境键]
                else:
                    表[环境键]=环境值
            结果=[]
            for 环境键,环境值 in 表.items():
                结果.append((环境键,环境值))
            return 进程环境(tuple(结果))
        条目=list(基线)#Windows：键大小写不敏感
        for 环境键,环境值 in 额外项:
            规范=环境键.upper()
            条目=[(继承,继承值) for 继承,继承值 in 条目 if 继承.upper()!=规范]
            条目.append((环境键,环境值))#按调用方大小写收下（含None墓碑）
        结果=[]
        for 环境键,环境值 in 条目:
            if 环境值 is not None:
                结果.append((环境键,环境值))
        return 进程环境(tuple(结果))

class 收集模式工具:
    '判断输出模式是不是有界收集对象'

    @staticmethod
    def 是否收集模式(模式:object)->bool:
        '输出模式是否为有界收集对象'
        return type(模式) is 收集模式

def 启动子进程(规格:启动规格,内部:dict|None=None)->object:
    '按规格的每路 stdio 处置 spawn 一棵隔离的分离进程树'
    #校验宽限和程序名，拼好环境与三路 stdio
    if 内部 is None:
        内部={}
    宽限=规格.宽限毫秒
    if isinstance(宽限,bool) or not isinstance(宽限,(int,float)) or not math.isfinite(宽限) or 宽限<=0 or 宽限>定时器延迟上限毫秒:
        raise 本地子进程错误(f'subprocess 的 graceMs 必须是不超过 {定时器延迟上限毫秒} 的正有限数')#与E2B提供方同一句
    溢出目录=受管进程绑定工具.准备受管进程绑定(内部).溢出目录
    平台=内部['platform'] if 'platform' in 内部 else None
    if 平台 is None:
        平台=节点平台工具.节点平台()
    组探针=内部['linuxProcessGroupHasLiveMembers'] if 'linuxProcessGroupHasLiveMembers' in 内部 else None
    if 组探针 is None:
        组探针=组内有活成员
    参数表=list(规格.参数)
    if len(参数表)==0 or 参数表[0] is None or len(str(参数表[0]))==0:
        raise 本地子进程错误('非法 argv：argv[0] 需要非空的程序名')
    程序=参数表[0]
    参数=参数表[1:]
    标准流=规格.标准流
    出模式=标准流.标准输出
    错模式=标准流.标准错误
    入模式=标准流.标准输入
    控制请求=标准流.控制
    环境=控制派生工具.控制环境(子环境工具.子环境(规格.环境),控制请求).转字典()
    入管道=PIPE if 入模式!='ignore' else DEVNULL
    出管道=None if 出模式=='inherit' else PIPE
    错管道=None if 错模式=='inherit' else PIPE
    启动参数={'args':[程序]+参数,'cwd':规格.工作目录 if 规格.工作目录!='' else None,'env':环境,'stdin':入管道,'stdout':出管道,'stderr':错管道}
    #拉起分离进程；POSIX 上控制管把子端放到 fd 7
    控制父=None
    控制子=None
    if 控制请求=='pipe':
        控制父,控制子=socket.socketpair()
        if 平台!='win32':
            def 放到控制描述符():
                '把继承套接字放到保留控制描述符'
                os.dup2(控制子.fileno(),子进程控制描述符)
            启动参数['pass_fds']=(控制子.fileno(),)
            启动参数['preexec_fn']=放到控制描述符
    if 平台!='win32':
        启动参数['start_new_session']=True
    孩子=Popen(**启动参数)
    if 控制子 is not None:
        控制子.close()
    孩子.控制=控制父
    #有界收集、整树探针，以及等到树自己退出
    标准输出收集=None
    标准误收集=None
    if 收集模式工具.是否收集模式(出模式) and 孩子.stdout is not None:
        溢出上限=出模式.溢出.最大字节 if 出模式.溢出 is not None else None
        标准输出收集=输出收集器(出模式.最大字节,溢出上限,'stdout',溢出目录)
    if 收集模式工具.是否收集模式(错模式) and 孩子.stderr is not None:
        溢出上限=错模式.溢出.最大字节 if 错模式.溢出 is not None else None
        标准误收集=输出收集器(错模式.最大字节,溢出上限,'stderr',溢出目录)

    状态=简易空间(正在观察=False,已结算=False,排空定时器=None,已请求终止=False)
    进程号=孩子.pid if 孩子.pid is not None else -1
    树静止=同步事件()
    观察锁=互斥锁()
    退出完成=同步事件()
    事实槽=[None]#第 0 项是退出事实；句柄按身份共享这个列表，不能换成 nonlocal

    def 树仍活()->bool:
        '分离树的根（或 POSIX 组）是否仍活着'
        if 树静止.is_set():
            return False
        if 进程号<=0:#从未启动
            return False
        if 平台=='win32':#Windows没有组存活探针
            return 孩子.poll() is None
        try:#POSIX：kill(0)探组
            os.kill(-进程号,0)
            if 状态.已结算 and 平台=='linux' and 组探针(进程号) is False:#只剩僵尸
                return False
            return True
        except OSError as 错误:
            错误号=错误.errno if 错误.errno is not None else None
            if 错误号==getattr(os,'ESRCH',3):#组不在
                return False
            if 错误号==getattr(os,'EPERM',1):#无权不等于不在
                return True
            return 孩子.poll() is None#其余：退到直接孩子

    def 观察树退出():
        '起一次整树退出观察线程；已起过则空操作'
        with 观察锁:
            if 状态.正在观察:
                return
            状态.正在观察=True
        def 轮询():
            '活着就继续轮询，缺席后记下静止'
            while 树仍活():
                time.sleep(0.015)#树退出等待的一拍
            树静止.set()
        工作=线程(target=轮询)
        工作.daemon=True#不挡住退出
        工作.start()

    def 终止():
        '阻塞到进程树自己退出，不发信号'
        观察树退出()
        树静止.wait()

    def 杀死()->bool:
        '终止整棵进程树。已结束返回 False；幂等。Windows 用 taskkill；POSIX 先 TERM 宽限后 KILL'
        if 状态.已结算 or 状态.已请求终止 or 孩子.poll() is not None:
            return False
        状态.已请求终止=True
        if 平台=='win32':
            子进程库.run(
                ['taskkill','/PID',str(进程号),'/T','/F'],
                stdout=DEVNULL,stderr=DEVNULL,
                creationflags=getattr(子进程库,'CREATE_NO_WINDOW',0),
            )
            return True
        try:
            os.killpg(进程号,signal.SIGTERM)
        except OSError:
            try:
                孩子.terminate()
            except OSError:
                return False

        def 升级():
            '宽限后仍未退出就 SIGKILL 整组'
            time.sleep(max(0.05,宽限/1000.0))
            if 状态.已结算:
                return
            try:
                os.killpg(进程号,signal.SIGKILL)
            except OSError:
                pass

        线程(target=升级,daemon=True).start()
        return True

    def 为宿主退出终止():
        '宿主退出时阻塞到进程树自己退出，不发 SIGKILL'
        终止()

    #一次性 stdin 写完即关，后台把管道读进收集器
    if type(入模式) is 标准输入批 and 孩子.stdin is not None:
        数据=入模式.数据 if 入模式.数据 is not None else b''
        if isinstance(数据,str):
            数据=数据.encode('utf-8')
        try:
            孩子.stdin.write(数据)
            孩子.stdin.close()
        except OSError:#EPIPE等；结局跟退出/输出走
            try:
                孩子.stdin.close()
            except OSError:
                pass

    def 挂收集(管道:object,收集器:输出收集器)->线程:
        '后台读管道直到 EOF'
        def 读():
            '逐块推入收集器'
            try:
                while True:
                    数据块=管道.read(65536)
                    if not 数据块:
                        break
                    收集器 << 数据块
            except OSError:#管道被毁
                pass#结算路径会封上收集器
            finally:
                try:
                    管道.close()
                except OSError:
                    pass#重复关闭无事
        工作=线程(target=读)
        工作.daemon=True#不挡住退出
        工作.start()
        return 工作

    出线程=挂收集(孩子.stdout,标准输出收集) if 标准输出收集 is not None else None
    错线程=挂收集(孩子.stderr,标准误收集) if 标准误收集 is not None else None

    #孩子退出后按宽限等管道排空，再结算一次
    def 清理():
        '卸排空定时器'
        定时=状态.排空定时器
        if 定时 is not None:
            定时()
        状态.排空定时器=None

    def 结算(退出码:int|None,信号名:str|None):
        '结算直接孩子结局'
        if 状态.已结算:
            return
        状态.已结算=True
        if 标准输出收集 is not None and 孩子.stdout is not None:
            try:
                孩子.stdout.close()
            except OSError:
                pass#收集线程会自己结束
        if 标准误收集 is not None and 孩子.stderr is not None:
            try:
                孩子.stderr.close()
            except OSError:
                pass
        if 标准输出收集 is not None:
            标准输出收集.封上()
        if 标准误收集 is not None:
            标准误收集.封上()
        清理()
        事实槽[0]=退出事实(退出码,信号名)
        退出完成.set()

    def 盯退出():
        '等进程结束，再以宽限等待收集管道排空后结算'
        等待码=孩子.wait()
        退出码=等待码
        信号名=None
        if 等待码 is not None and 等待码<0:#POSIX负码表示信号
            退出码=None#死于信号则退出码为null
            try:
                信号名=signal.Signals(-等待码).name
            except ValueError:
                信号名=None
        def 强制结算():
            '用 exit 的码强制结算'
            结算(退出码,信号名)
        定时=线程调度器.排期(宽限,强制结算)
        状态.排空定时器=定时
        if 出线程 is not None:
            出线程.join()
        if 错线程 is not None:
            错线程.join()
        结算(退出码,信号名)

    盯线程=线程(target=盯退出)
    盯线程.daemon=True#不挡住退出
    盯线程.start()

    #交回句柄。终止和等待都只等树自己缺席
    def 等待退出(等待信号:object=None)->bool:
        '阻塞到整树自己静止，返回 True。等待信号不往下传，也不拿来中止'
        观察树退出()
        树静止.wait()
        return True

    收集流=收集输出集合(标准输出收集,标准误收集)

    class 本地句柄:
        '本地扩展句柄：终止与宿主退出都等到树自己退出'
        def __init__(自身):
            '保存管道与控制面'
            自身.进程号=进程号
            自身.标准输入=孩子.stdin if 入模式=='pipe' else None#仅pipe暴露
            自身.标准输出=孩子.stdout if 出模式=='pipe' else None
            自身.标准错误=孩子.stderr if 错模式=='pipe' else None
            自身.控制=控制派生工具.控制管道(孩子,控制请求)
            自身.收集=收集流
            自身.完成=退出完成#孩子结局已写下
            自身.退出事实=事实槽#列表第 0 项是退出事实
            自身.终止=终止
            自身.杀死=杀死
            自身.为宿主退出终止=为宿主退出终止
            自身.等待退出=等待退出

    return 本地句柄()

class 受管句柄工具:
    '把受管启动交回的管道收成与普通启动相同的句柄'

    @staticmethod
    def 绑定受管进程(规格:启动规格,启动结果:object,内部:dict|None=None)->object:
        '把受管启动交回的管道收成与普通启动相同的句柄'
        if 内部 is None:
            内部={}
        溢出目录=受管进程绑定工具.准备受管进程绑定(内部).溢出目录
        出模式=规格.标准流.标准输出
        错模式=规格.标准流.标准错误
        入模式=规格.标准流.标准输入
        标准输出收集=None
        标准误收集=None
        if 收集模式工具.是否收集模式(出模式) and 启动结果.标准输出 is not None:
            溢出上限=出模式.溢出.最大字节 if 出模式.溢出 is not None else None
            标准输出收集=输出收集器(出模式.最大字节,溢出上限,'stdout',溢出目录)
        if 收集模式工具.是否收集模式(错模式) and 启动结果.标准错误 is not None:
            溢出上限=错模式.溢出.最大字节 if 错模式.溢出 is not None else None
            标准误收集=输出收集器(错模式.最大字节,溢出上限,'stderr',溢出目录)
        退出完成=同步事件()
        事实槽=[None]

        def 挂收集(管道:object,收集器:输出收集器)->线程:
            '后台读管道直到 EOF'
            def 读():
                '逐块推入收集器'
                try:
                    while True:
                        数据块=管道.read(65536)
                        if not 数据块:
                            break
                        收集器 << 数据块
                except OSError:
                    pass
                finally:
                    try:
                        管道.close()
                    except OSError:
                        pass
            工作=线程(target=读)
            工作.daemon=True
            工作.start()
            return 工作

        if 标准输出收集 is not None:
            挂收集(启动结果.标准输出,标准输出收集)
        if 标准误收集 is not None:
            挂收集(启动结果.标准错误,标准误收集)

        #一次性 stdin 写完即关，目标经载体读到数据再读到 EOF
        if type(入模式) is 标准输入批 and 启动结果.标准输入 is not None:
            数据=入模式.数据 if 入模式.数据 is not None else b''
            if isinstance(数据,str):
                数据=数据.encode('utf-8')
            try:
                启动结果.标准输入.write(数据)
                启动结果.标准输入.close()
            except OSError:#EPIPE等；结局跟退出/输出走
                try:
                    启动结果.标准输入.close()
                except OSError:
                    pass

        def 盯退出():
            '等直接结局写下后封上收集器；失败放在事实槽第 0 项，最后释放私有启动文件'
            启动结果.直接.done.wait()
            if 标准输出收集 is not None:
                标准输出收集.封上()
            if 标准误收集 is not None:
                标准误收集.封上()
            错误=getattr(启动结果.直接,'错误',None)
            事实槽[0]=错误 if 错误 is not None else 启动结果.直接.退出事实[0]
            退出完成.set()
            清理=getattr(启动结果.所有者,'清理',None)
            if callable(清理):
                try:
                    清理()
                except Exception:
                    pass#残留只留在私有目录里，不掩盖已经写下的结局
        线程(target=盯退出,daemon=True).start()

        def 终止():
            '等到受管范围自己退出'
            启动结果.所有者.等待退出()

        def 杀死()->bool:
            '向受管范围请求终止。所有者没有终止动作时交出 False'
            请求=getattr(启动结果.所有者,'请求终止',None)
            if 请求 is None:
                return False
            return bool(请求())

        def 等待退出(等待信号:object=None)->bool:
            '阻塞到受管范围自己退出'
            启动结果.所有者.等待退出()
            return True

        收集流=收集输出集合(标准输出收集,标准误收集)

        class 本地句柄:
            '受管启动句柄'
            def __init__(自身):
                '保存管道与控制面'
                自身.进程号=-1
                自身.标准输入=启动结果.标准输入 if 入模式=='pipe' else None
                自身.标准输出=启动结果.标准输出 if 出模式=='pipe' else None
                自身.标准错误=启动结果.标准错误 if 错模式=='pipe' else None
                自身.控制=启动结果.控制
                自身.收集=收集流
                自身.完成=退出完成
                自身.退出事实=事实槽
                自身.终止=终止
                自身.杀死=杀死
                自身.为宿主退出终止=终止
                自身.等待退出=等待退出

        return 本地句柄()
