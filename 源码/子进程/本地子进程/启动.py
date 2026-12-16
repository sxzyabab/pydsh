import math,os,signal,socket,subprocess as 子进程库,time
from types import SimpleNamespace as 简易空间
from threading import Event as 同步事件,Lock as 互斥锁,Thread as 线程
from ...工具.线程调度 import 排期
from subprocess import Popen,DEVNULL,PIPE
from ...工具.超时 import 定时器延迟上限毫秒
from ..子进程 import 擦洗父环境
from ..子进程 import 子进程控制描述符
from .进程检查 import 组内有活成员,节点平台
from .异常 import 本地子进程错误
from .输出 import 输出收集器,准备受管进程绑定
from .控制派生 import 控制环境,控制管道

__all__=('子环境','输出收集器','启动子进程','准备受管进程绑定')

def 子环境(额外=None):
    '显式调用方条目按目标平台的环境键语义覆盖清洗后的父基线。字符串有意恢复或覆盖一条；显式 None 墓碑则删掉一条普通环境条目。额外是 dict'
    环境=擦洗父环境()
    if 节点平台()!='win32':
        合并=dict(环境)
        if 额外 is not None:
            for 环境键,环境值 in 额外.items():
                if 环境值 is None:
                    合并.pop(环境键,None)
                else:
                    合并[环境键]=环境值
        return 合并
    条目=list(环境.items())#Windows：键大小写不敏感
    for 环境键,环境值 in ({} if 额外 is None else 额外).items():
        规范=环境键.upper()
        条目=[(继承,继承值) for 继承,继承值 in 条目 if 继承.upper()!=规范]
        条目.append((环境键,环境值))#按调用方大小写收下（含None墓碑）
    结果={}
    for 环境键,环境值 in 条目:
        if 环境值 is not None:
            结果[环境键]=环境值
    return 结果

def 是否收集模式(模式):
    '输出模式是否为有界收集对象'
    return 模式!='pipe' and 模式!='inherit'

def 启动子进程(规格,内部=None):
    '按规格的每路 stdio 处置 spawn 一棵隔离的分离进程树。规格与内部覆盖都是 dict'
    #校验宽限和程序名，拼好环境与三路 stdio
    if 内部 is None:
        内部={}
    宽限=规格['graceMs']
    if isinstance(宽限,bool) or not isinstance(宽限,(int,float)) or not math.isfinite(宽限) or 宽限<=0 or 宽限>定时器延迟上限毫秒:
        raise 本地子进程错误('subprocess 的 graceMs 必须是不超过 '+str(定时器延迟上限毫秒)+' 的正有限数')#与E2B提供方同一句
    溢出目录=准备受管进程绑定(内部)['spillDir']
    平台=内部['platform'] if 'platform' in 内部 else None
    if 平台 is None:
        平台=节点平台()
    组探针=内部['linuxProcessGroupHasLiveMembers'] if 'linuxProcessGroupHasLiveMembers' in 内部 else None
    if 组探针 is None:
        组探针=组内有活成员
    参数表=list(规格['argv']) if 'argv' in 规格 and 规格['argv'] is not None else []
    if len(参数表)==0 or 参数表[0] is None or len(str(参数表[0]))==0:
        raise 本地子进程错误('非法 argv：argv[0] 需要非空的程序名')
    程序=参数表[0]
    参数=参数表[1:]
    标准流=规格['stdio']
    出模式=标准流['stdout']
    错模式=标准流['stderr']
    入模式=标准流['stdin']
    控制请求=标准流['control'] if 'control' in 标准流 else None
    环境=控制环境(子环境(规格['env'] if 'env' in 规格 else None),控制请求)
    入管道=PIPE if 入模式!='ignore' else DEVNULL
    出管道=None if 出模式=='inherit' else PIPE
    错管道=None if 错模式=='inherit' else PIPE
    启动参数={'args':[程序]+参数,'cwd':规格['cwd'] if 'cwd' in 规格 else None,'env':环境,'stdin':入管道,'stdout':出管道,'stderr':错管道}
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
    if 是否收集模式(出模式) and 孩子.stdout is not None:
        溢出=出模式['spill'] if 'spill' in 出模式 else None
        标准输出收集=输出收集器(出模式['maxBytes'],溢出['maxBytes'] if 溢出 is not None else None,'stdout',溢出目录)
    if 是否收集模式(错模式) and 孩子.stderr is not None:
        溢出=错模式['spill'] if 'spill' in 错模式 else None
        标准误收集=输出收集器(错模式['maxBytes'],溢出['maxBytes'] if 溢出 is not None else None,'stderr',溢出目录)

    状态=简易空间(正在观察=False,已结算=False,排空定时器=None,已请求终止=False)
    pid=孩子.pid if 孩子.pid is not None else -1
    树静止=同步事件()
    观察锁=互斥锁()
    退出完成=同步事件()
    退出事实=[None]#第 0 项是退出码和信号；句柄按身份共享这个列表，不能换成 nonlocal

    def 树仍活():
        '分离树的根（或 POSIX 组）是否仍活着'
        if 树静止.is_set():
            return False
        if pid<=0:#从未启动
            return False
        if 平台=='win32':#Windows没有组存活探针
            return 孩子.poll() is None
        try:#POSIX：kill(0)探组
            os.kill(-pid,0)
            if 状态.已结算 and 平台=='linux' and 组探针(pid) is False:#只剩僵尸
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

    def 杀死():
        '终止整棵进程树。已结束返回 False；幂等。Windows 用 taskkill；POSIX 先 TERM 宽限后 KILL'
        if 状态.已结算 or 状态.已请求终止 or 孩子.poll() is not None:
            return False
        状态.已请求终止=True
        if 平台=='win32':
            子进程库.run(
                ['taskkill','/PID',str(pid),'/T','/F'],
                stdout=DEVNULL,stderr=DEVNULL,
                creationflags=getattr(子进程库,'CREATE_NO_WINDOW',0),
            )
            return True
        try:
            os.killpg(pid,signal.SIGTERM)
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
                os.killpg(pid,signal.SIGKILL)
            except OSError:
                pass

        线程(target=升级,daemon=True).start()
        return True

    def 为宿主退出终止():
        '宿主退出时阻塞到进程树自己退出，不发 SIGKILL'
        终止()

    #一次性 stdin 写完即关，后台把管道读进收集器
    if isinstance(入模式,dict) and 孩子.stdin is not None:
        数据=入模式['data'] if 'data' in 入模式 and 入模式['data'] is not None else b''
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

    def 挂收集(管道,收集器):
        '后台读管道直到 EOF'
        def 读():
            '逐块推入收集器'
            try:
                while True:
                    数据块=管道.read(65536)
                    if not 数据块:
                        break
                    收集器.推入(数据块)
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

    def 结算(退出码,信号名):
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
        退出事实[0]={'exitCode':退出码,'signal':信号名}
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
        定时=排期(宽限,强制结算)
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
    def 等待退出(等待信号=None):
        '阻塞到整树自己静止，返回 True。等待信号不往下传，也不拿来中止'
        观察树退出()
        树静止.wait()
        return True

    收集流={}
    if 标准输出收集 is not None:
        收集流['stdout']=标准输出收集
    if 标准误收集 is not None:
        收集流['stderr']=标准误收集

    class 本地句柄:
        '本地扩展句柄：终止与宿主退出都等到树自己退出'
        def __init__(自身):
            '保存管道与控制面'
            自身.pid=pid
            自身.stdin=孩子.stdin if 入模式=='pipe' else None#仅pipe暴露
            自身.stdout=孩子.stdout if 出模式=='pipe' else None
            自身.stderr=孩子.stderr if 错模式=='pipe' else None
            自身.control=控制管道(孩子,控制请求)
            自身.collected=收集流
            自身.done=退出完成#孩子结局已写下
            自身.退出事实=退出事实#列表第 0 项是退出码和信号
            自身.终止=终止
            自身.杀死=杀死
            自身.为宿主退出终止=为宿主退出终止
            自身.等待退出=等待退出

    return 本地句柄()
