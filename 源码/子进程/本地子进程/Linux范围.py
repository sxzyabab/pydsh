from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from collections.abc import Callable as 可调用
lazy import errno,json,os,re,signal,socket,sys,time
if os.name!='nt':#fcntl 只有 POSIX 有
    import fcntl
lazy from dataclasses import dataclass as 数据类
lazy from threading import Event as 同步事件,Lock as 互斥锁,Thread as 线程
lazy from types import SimpleNamespace as 简易空间
lazy from secrets import token_hex
lazy from subprocess import Popen,DEVNULL,PIPE,run as 同步跑
lazy from ...基础设施.通用工具 import 紧凑json编码
lazy from ...存储.临时目录 import 临时目录工具
lazy from ..子进程 import 子进程控制描述符
lazy from .启动 import 子环境工具
lazy from .异常 import 本地子进程错误
lazy from .控制派生 import 控制派生工具
lazy from ..子进程.类型 import 退出事实
if 仅类型检查:
    from ..子进程 import 启动规格,终端启动规格,进程环境

__all__=(#仅中文公开名
    '探测Linux引导','探测Linux范围','探测Linux管理器','探测Linux原生',
    '准备Linux终端范围','启动Linux范围',
)

systemctl超时毫秒=5_000
范围初始轮询间隔毫秒=50
缺失单元=re.compile(r'\bunit\b[^\r\n]*(?:could not be found|not found|not loaded)',re.I)
数字任务=re.compile(r'^[0-9]+\Z')#TasksCurrent数字
runner环境键='DSH_SUBPROCESS_RUNNER'#私有 runner 选择器
runner控制前缀=('NODE_','TSX_')#引导前清掉的控制前缀
标准描述符=(0,1,2)#stdin/stdout/stderr
F_GETFD=1#取 fd 标志
F_SETFD=2#设 fd 标志
FD_CLOEXEC=1#close-on-exec
缓存Execve=None#懒加载 libc execve

class Linux范围工具:
    'Linux systemd 范围启动与运行器协议辅助'

    @staticmethod
    def 锁json(待编码:object)->str:
        '按对拍锁写出 JSON 文本'
        return 紧凑json编码(待编码)

    @staticmethod
    def 管理器环境()->进程环境:
        'C 语言环境，去掉 SYSTEMD_LOG_TARGET'
        环境=子环境工具.子环境({'LC_ALL':'C'})
        环境.pop('SYSTEMD_LOG_TARGET',None)
        return 环境

    @staticmethod
    def 查询systemctl(命令:str,参数:list)->命令结果:
        '同步跑 systemctl 并收成状态/输出'
        try:
            完成=同步跑([命令]+list(参数),capture_output=True,text=True,encoding='utf-8',env=Linux范围工具.管理器环境())#不因时限杀掉查询
            return 命令结果(完成.returncode,完成.stdout,完成.stderr)
        except OSError as 错误:
            return 命令结果(None,'','',错误,True)

    @staticmethod
    def 单元词干(前缀:str)->str:
        '前缀-pid-随机'
        return f'{前缀}-{str(os.getpid())}-{token_hex(6)}'

    @staticmethod
    def 可中止睡眠(延迟毫秒:int|float,信号:object=None):
        '睡指定毫秒'
        time.sleep(延迟毫秒/1000)

    @staticmethod
    def 系统错误(errno值:int|None,系统调用:str,路径:str|None=None,说明:str|None=None)->OSError:
        '按 errno 交回 FileNotFoundError、FileExistsError、PermissionError 或 OSError'
        if 说明 is None:
            码名=errno.errorcode.get(errno值,'EIO')
            详情=os.strerror(errno值) if errno值 else str(errno值)
            主语=系统调用 if 路径 is None else f"{系统调用} '{路径}'"
            说明=f'{码名}: {详情}, {主语}'
        if errno值==errno.ENOENT:
            类型=FileNotFoundError
        elif errno值==errno.EEXIST:
            类型=FileExistsError
        elif errno值==errno.EACCES or errno值==errno.EPERM:
            类型=PermissionError
        elif errno值==errno.ENOTDIR:
            类型=NotADirectoryError
        elif errno值==errno.EISDIR:
            类型=IsADirectoryError
        else:
            类型=OSError
        if 路径 is None:
            return 类型(errno值,说明)
        return 类型(errno值,说明,路径)

    @staticmethod
    def 加载LinuxExecve()->可调用:
        '首次使用时准备 execve 与 fcntl。走标准库，不绑 libc'
        global 缓存Execve
        if 缓存Execve is not None:
            return 缓存Execve
        def 执行映像替换(文件:str,参数表:list,环境:object):
            '清标准 fd 的 CLOEXEC 后 execve；失败抛错'
            for 描述符 in 标准描述符:
                try:
                    标志=fcntl.fcntl(描述符,F_GETFD)
                except OSError as 错误:
                    raise Linux范围工具.系统错误(错误.errno,'fcntl')
                if (标志&FD_CLOEXEC)==0:
                    continue
                try:
                    fcntl.fcntl(描述符,F_SETFD,标志&~FD_CLOEXEC)
                except OSError as 错误:
                    raise Linux范围工具.系统错误(错误.errno,'fcntl')
            环境表=环境.转字典() if hasattr(环境,'转字典') else 环境
            try:
                os.execve(文件,list(参数表),环境表)
            except OSError as 错误:
                raise Linux范围工具.系统错误(错误.errno,'execve',文件)
        缓存Execve=执行映像替换
        return 缓存Execve

    @staticmethod
    def 是否记录(待验:object)->bool:
        '对象且非 list'
        return isinstance(待验,dict)

    @staticmethod
    def 键集精确(待验:dict,必需:list,可选:object=None)->bool:
        '必需齐全且无多余键'
        if 可选 is None:
            可选=()
        允许=set(list(必需)+list(可选))
        for 字段名 in 必需:
            if 字段名 not in 待验:
                return False
        for 字段名 in 待验:
            if 字段名 not in 允许:
                return False
        return True

    @staticmethod
    def 解析错误结果(待验:dict)->dict:
        '解析 type=error 的启动错误'
        if not Linux范围工具.键集精确(待验,['type','error']) or not 是否序列化Runner错误(待验['error']):
            raise 本地子进程错误('子进程运行器给出了无效的错误结果')
        if 待验['type']!='error':
            raise 本地子进程错误('子进程运行器给出了未知的错误结果')
        return {'type':'error','error':待验['error']}

    @staticmethod
    def 创建Linux启动文件(请求:dict)->dict:
        '创建启动目录与一份完整启动请求'
        目录=临时目录工具.开临时目录('subprocess-launch')
        文件={'directory':目录,'requestPath':os.path.join(目录,'launch-request.json'),'startupErrorPath':os.path.join(目录,'startup-error.json')}
        try:
            描述符=os.open(文件['requestPath'],os.O_CREAT|os.O_EXCL|os.O_WRONLY)
            try:
                os.write(描述符,Linux范围工具.锁json(请求).encode('utf-8'))
            finally:
                os.close(描述符)
            return 文件
        except BaseException:
            Linux范围工具.清理Linux启动文件(文件)
            raise

    @staticmethod
    def 读取Linux启动错误(路径:str)->dict|None:
        '若引导发布了预 exec 错误则读取'
        if not os.path.exists(路径):
            return None
        with open(路径,'r',encoding='utf-8') as 句柄:
            解析体=json.loads(句柄.read())
        if not Linux范围工具.是否记录(解析体):
            raise 本地子进程错误('子进程运行器给出了无效的启动错误')
        return Linux范围工具.解析错误结果(解析体)

    @staticmethod
    def 反序列化Runner错误(序列化:dict)->Exception:
        '从严格 runner 记录重建错误。线上 errno 名收成 OSError 子类'
        消息=序列化['message']
        路径=序列化['path'] if 'path' in 序列化 else None
        if 'code' not in 序列化:
            return 本地子进程错误(消息)
        号=getattr(errno,序列化['code'],None)
        if type(号) is not int:
            return 本地子进程错误(消息)
        调用=序列化['syscall'] if 'syscall' in 序列化 else 'runner'
        return Linux范围工具.系统错误(号,调用,路径,消息)

    @staticmethod
    def 清理Linux启动文件(文件:dict):
        '仅尽力移除为本 spawn 创建的私有路径'
        try:
            if os.path.islink(文件['directory']):
                os.unlink(文件['directory'])
                return
            for 路径 in (文件['requestPath'],文件['startupErrorPath']):
                try:
                    os.unlink(路径)
                except OSError as 错误:
                    if 错误.errno!=os.ENOENT:
                        raise 错误
            os.rmdir(文件['directory'])
        except OSError:
            return#崩溃残渣保持私有

    @staticmethod
    def 解析Runner调用()->list:
        '当前解释器以模块方式拉起本包引导入口'
        #按脚本路径执行时 __package__ 为空，引导入口顶部的相对导入当场失败，所以走 -m
        return [sys.executable,'-m',__package__+'.引导入口']

    @staticmethod
    def runner环境(选择器:str,调用:list|None=None)->进程环境:
        '构建引导安全环境；目标覆盖经请求到达'
        环境=子环境工具.子环境()
        清掉=[]
        for 环境名 in 环境:
            规范=环境名.upper()
            for 前缀 in runner控制前缀:
                if 规范.startswith(前缀):
                    清掉.append(环境名)
                    break
        for 环境名 in 清掉:
            环境.pop(环境名,None)
        环境[runner环境键]=选择器
        环境['SYSTEMD_LOG_TARGET']='null'
        return 环境

    @staticmethod
    def 获取内部(内部:dict|None,缝名:str,缺省:object)->object:
        '内部覆盖或生产缺省'
        if 内部 is None or 缝名 not in 内部 or 内部[缝名] is None:
            return 缺省
        return 内部[缝名]

    @staticmethod
    def 范围参数(单元基:str,调用:list,参数表:object)->list:
        'systemd-run 的 scope 参数表'
        return ['--user','--scope','--quiet','--collect','--expand-environment=no',f'--unit={单元基}','--']+list(调用)+['--']+list(参数表)

def 静默systemd环境()->进程环境:
    'C 语言环境且 systemd 日志丢弃'
    return 子环境工具.子环境({'LC_ALL':'C','SYSTEMD_LOG_TARGET':'null'})

@数据类(frozen=True)
class 命令结果:
    '一次 systemctl 查询。带错误时错误是抛出的 OSError'
    状态:object
    标准输出:str
    标准错误:str
    错误:object=None
    带错误:bool=False

@数据类(frozen=True)
class 单元状态:
    'systemctl show 的三栏。当前任务未设置时是 None，键仍然在'
    加载态:object
    活动态:object
    当前任务:object

def 是否序列化Runner错误(待验:object)->bool:
    '有界 name/message 与可选 code/syscall/path'
    if not Linux范围工具.是否记录(待验) or not Linux范围工具.键集精确(待验,['name','message'],['code','syscall','path']):
        return False
    if not isinstance(待验['name'],str) or not isinstance(待验['message'],str):
        return False
    if 'code' in 待验 and not isinstance(待验['code'],str):
        return False
    if 'syscall' in 待验 and not isinstance(待验['syscall'],str):
        return False
    if 'path' in 待验 and not isinstance(待验['path'],str):
        return False
    return True

def runner调用可用(调用:list|None=None)->bool:
    '不执行探针模式地检查可执行文件与入口路径'
    if 调用 is None:
        调用=Linux范围工具.解析Runner调用()
    try:
        可执行=调用[0]
        if os.path.isabs(可执行) and (not os.path.isfile(可执行) or not os.access(可执行,os.X_OK)):
            return False
        入口=调用[-1]
        if 入口!=可执行 and os.path.isabs(入口) and not os.access(入口,os.R_OK):
            return False
        return True
    except OSError:
        return False

def runner标准流(规格:启动规格)->tuple:
    '直接 Linux 目标 stdio；可选控制管占 fd 7'
    标准流=规格.标准流
    标准输入处置=DEVNULL if 标准流.标准输入=='ignore' else PIPE
    标准输出处置=None if 标准流.标准输出=='inherit' else PIPE
    标准错误处置=None if 标准流.标准错误=='inherit' else PIPE
    return 标准输入处置,标准输出处置,标准错误处置

def 探测Linux引导(内部:dict|None=None)->bool:
    '不经探针模式确认本精确 runner 入口与 libc execve 绑定'
    if 内部 is None:
        内部={}
    try:
        Linux范围工具.获取内部(内部,'loadLinuxExecve',Linux范围工具.加载LinuxExecve)()
        if 'runnerInvocation' in 内部 and 内部['runnerInvocation'] is not None:
            调用=内部['runnerInvocation']
        else:
            调用=Linux范围工具.获取内部(内部,'resolveRunnerInvocation',Linux范围工具.解析Runner调用)()
        return Linux范围工具.获取内部(内部,'runnerAvailable',runner调用可用)(调用)
    except (本地子进程错误,OSError):
        return False

def 探测Linux范围(内部:dict|None=None)->bool:
    '在选择原生启动前确认当前字面 argv 瞬态 scope 支持'
    if 内部 is None:
        内部={}
    单元基=Linux范围工具.单元词干('dsh-subprocess-probe')
    跑=Linux范围工具.获取内部(内部,'spawnSync',同步跑)
    参数=[
        '--user','--scope','--quiet','--collect','--expand-environment=no',
        f'--unit={单元基}','--',
        Linux范围工具.获取内部(内部,'systemctl','systemctl'),
        '--user','show',f'{单元基}.scope','--property=ActiveState','--value',
    ]
    try:
        完成=跑([Linux范围工具.获取内部(内部,'systemdRun','systemd-run')]+参数,env=静默systemd环境(),stdout=DEVNULL,stderr=DEVNULL)#不因时限杀掉查询
        return 完成.returncode==0
    except OSError:
        return False

def 探测Linux管理器(内部:dict|None=None)->bool:
    '在正向深探针后确认当前用户管理器仍可达'
    if 内部 is None:
        内部={}
    跑=Linux范围工具.获取内部(内部,'spawnSync',同步跑)
    try:
        完成=跑([Linux范围工具.获取内部(内部,'systemctl','systemctl'),'--user','show','--property=Version','--value'],env=Linux范围工具.管理器环境(),stdout=DEVNULL,stderr=DEVNULL)#不因时限杀掉查询
        return 完成.returncode==0
    except OSError:
        return False

def 探测Linux原生(内部:dict|None=None)->bool:
    '为一次合格 spawn 复核每个 Linux 原生先决'
    return 探测Linux引导(内部) and 探测Linux范围(内部)

class Linux范围启动:
    '引导消费'
    def __init__(自身,文件:dict,种类:str):
        '记下启动文件与种类'
        自身.文件=文件
        自身.种类=种类

    def 结算结局(自身,结局:退出事实)->退出事实:
        '读启动错误；请求未消费则抛'
        启动=Linux范围工具.读取Linux启动错误(自身.文件['startupErrorPath'])
        if 启动 is not None:
            raise Linux范围工具.反序列化Runner错误(启动['error'])
        if os.path.exists(自身.文件['requestPath']):
            raise 本地子进程错误(f'{自身.种类} 范围在引导程序消费启动请求之前就退出了')
        return 结局

class 直接范围:
    '直接进程是否仍在跑'
    def __init__(自身,是否在运行:可调用):
        '记下在跑探针'
        自身._是否在运行=是否在运行

    def 是否在运行(自身)->bool:
        '直接进程是否仍在跑'
        return 自身._是否在运行()

class Systemd范围所有者:
    '整范围结算使用的平台所有者。发信号与宿主退出都只等范围自己变空'
    def __init__(自身,单元:str,启动:Linux范围启动,直接:直接范围,systemctl路径:str,同步运行回调:可调用,查询:可调用,睡眠:可调用):
        '记下单元、启动结算、直接范围与 systemd 缝'
        自身.单元=单元
        自身.启动=启动
        自身.直接=直接
        自身.systemctl=systemctl路径
        自身.同步运行=同步运行回调
        自身.查询=查询
        自身.睡眠=睡眠
        自身.建立='pending'
        自身.已停=False
        自身._观察完成=None
        自身._观察错误=None#这次观察的错误槽，失败后清掉以允许重试
        自身._观察锁=互斥锁()
        自身.唤醒代际=0
        自身._唤醒事件=同步事件()
        自身._唤醒代际快照=0

    def 检查任务数(自身)->int|None:
        '统计原生范围内的任务数；不可观察则为 None'
        完成=自身.同步运行([自身.systemctl,'--user','show','--property=LoadState','--property=ActiveState','--property=TasksCurrent',自身.单元],capture_output=True,text=True,encoding='utf-8',env=Linux范围工具.管理器环境())#不因时限杀掉查询
        if 完成.returncode!=0 or not isinstance(完成.stdout,str):
            return None
        状态=自身.解析单元状态(完成.stdout)
        if 状态.加载态=='loaded' and 状态.活动态=='active':
            return 状态.当前任务
        return None

    def 发信号(自身,信号:object):
        '不向受管范围投递信号。调用方要发信号时，改为等到范围自己退出'
        自身.等待退出()

    def 为宿主退出终止(自身):
        '宿主退出时等到范围自己变空，不发 SIGKILL'
        自身.等待退出()

    def 观察请求消费(自身):
        '请求已消费则标记已建立'
        if 自身.建立=='pending' and not os.path.exists(自身.启动.文件['requestPath']):
            自身.建立='established'

    def 单元缺席(自身)->bool:
        '缺席路径；已建立则否'
        自身.观察请求消费()
        if 自身.建立=='established':
            return False
        if (not 自身.直接.是否在运行()) and os.path.exists(自身.启动.文件['requestPath']):
            return False
        return True

    def 解析单元状态(自身,标准输出:str)->单元状态:
        '解析 LoadState/ActiveState/TasksCurrent'
        属性表={}
        for 状态行 in 标准输出.splitlines():
            if 状态行=='':
                continue
            分隔=状态行.find('=')
            if 分隔<=0:
                raise 本地子进程错误(f'systemctl 为 {自身.单元} 返回了畸形状态：{Linux范围工具.锁json(标准输出.strip())}')
            属性名=状态行[:分隔]
            if 属性名 in 属性表:
                raise 本地子进程错误(f'systemctl 为 {自身.单元} 返回了重复的 {属性名}')
            属性表[属性名]=状态行[分隔+1:]
        加载态=属性表['LoadState'] if 'LoadState' in 属性表 else None
        活动态=属性表['ActiveState'] if 'ActiveState' in 属性表 else None
        报告的任务=属性表['TasksCurrent'] if 'TasksCurrent' in 属性表 else None
        当前任务=None if 报告的任务=='[not set]' else 报告的任务#未设置则缺席
        期望键数=2 if 报告的任务 is None else 3
        if len(属性表)!=期望键数 or 加载态 is None or 活动态 is None:
            raise 本地子进程错误(f'systemctl 为 {自身.单元} 返回了不完整状态：{Linux范围工具.锁json(标准输出.strip())}')
        if 当前任务 is not None and 数字任务.fullmatch(当前任务) is None:
            raise 本地子进程错误(f'systemctl 为 {自身.单元} 返回了非数字的 TasksCurrent：{Linux范围工具.锁json(当前任务)}')
        return 单元状态(加载态,活动态,None if 当前任务 is None else int(当前任务))

    def 范围活动(自身)->bool:
        '查询单元；活动则 True'
        自身.观察请求消费()
        代际=自身.唤醒代际
        结果=自身.查询(自身.systemctl,['--user','show',自身.单元,'--property=LoadState','--property=ActiveState','--property=TasksCurrent'])
        if 代际!=自身.唤醒代际:#查询开始后被唤醒，这次结果不能当缺席
            return True
        输出=f"{结果.标准输出}\n{结果.标准错误}"
        if 结果.状态==0:
            状态=自身.解析单元状态(结果.标准输出)
            if 状态.加载态=='not-found' and 状态.活动态=='inactive':
                return 自身.单元缺席()
            if 状态.加载态!='loaded':
                raise 本地子进程错误(f"systemctl 为 {自身.单元} 返回了未知状态：{Linux范围工具.锁json({'loadState':状态.加载态,'activeState':状态.活动态})}")
            自身.建立='established'
            if 状态.活动态=='inactive' or 状态.活动态=='failed':
                return False
            if 状态.活动态 not in ('active','activating','reloading','deactivating'):
                raise 本地子进程错误(f"systemctl 为 {自身.单元} 返回了未知的 ActiveState：{Linux范围工具.锁json(状态.活动态)}")
            return True
        if not 缺失单元.search(输出):
            if 结果.带错误 and 结果.错误 is not None:
                raise 结果.错误
            raise 本地子进程错误(f"systemctl 无法读取 {自身.单元}：{输出.strip() or ('退出 '+str(结果.状态))}")
        return 自身.单元缺席()

    def 唤醒观察(自身):
        '代际加一并唤醒等待'
        自身.唤醒代际+=1
        自身._唤醒事件.set()

    def 等待轮询(自身,延迟毫秒:int|float,代际:int):
        '睡或被唤醒；代际过期则立即返回'
        if 代际!=自身.唤醒代际:
            return
        自身._唤醒事件.clear()
        自身._唤醒代际快照=代际
        截止=time.monotonic()+延迟毫秒/1000
        while time.monotonic()<截止:
            if 自身.唤醒代际!=代际:
                return
            剩余=截止-time.monotonic()
            if 剩余<=0:
                break
            自身._唤醒事件.wait(min(0.02,剩余))
            自身._唤醒事件.clear()

    def 等待退出(自身):
        '阻塞到受管范围变空。观察失败则抛出，失败后再调用可重试'
        if 自身.已停:
            return
        #已有观察就跟上；否则由本线程跑循环
        with 自身._观察锁:
            if 自身._观察完成 is not None:
                完成=自身._观察完成
                错误槽=自身._观察错误
                负责=False
            else:
                完成=同步事件()
                错误槽=[None]#失败写在第 0 项；自身._观察错误按身份共享这个列表，不能换成 nonlocal
                自身._观察完成=完成
                自身._观察错误=错误槽
                负责=True
        #跟随者只等这次结束，失败则原样抛出
        if not 负责:
            完成.wait()
            if 错误槽[0] is not None:
                raise 错误槽[0]
            return
        #负责者轮询到范围变空；失败先叫醒跟随者再清槽，允许重试
        try:
            轮询间隔毫秒=范围初始轮询间隔毫秒
            代际=自身.唤醒代际
            while 自身.范围活动():
                自身.等待轮询(轮询间隔毫秒,代际)
                代际=自身.唤醒代际
                if 自身.建立=='established':
                    轮询间隔毫秒=min(轮询间隔毫秒*2,systemctl超时毫秒)
            自身.已停=True
        except BaseException as 错误:
            错误槽[0]=错误
            完成.set()
            with 自身._观察锁:
                if 自身._观察完成 is 完成:
                    自身._观察完成=None
                    自身._观察错误=None
            raise
        完成.set()

    def 清理(自身):
        '释放提供方私有协议制品'
        Linux范围工具.清理Linux启动文件(自身.启动.文件)

def 直接结局(孩子:object,启动:Linux范围启动)->object:
    '后台等孩子退出。返回记录的 done 是 threading.Event，退出事实[0] 是结局，错误是结算失败'
    完成=同步事件()
    事实=[None]#第 0 项是退出码和信号；记录.退出事实按身份共享这个列表，不能换成 nonlocal
    记录=简易空间(done=完成,退出事实=事实,错误=None)
    def 盯退出():
        '等退出后把事实写在记录上，再唤醒等待者'
        try:
            等待码=孩子.wait()
            退出码=等待码
            信号名=None
            if 等待码 is not None and 等待码<0:#POSIX 负码表示信号
                退出码=None
                try:
                    信号名=signal.Signals(-等待码).name
                except ValueError:
                    信号名=None
            事实[0]=启动.结算结局(退出事实(退出码,信号名))
        except BaseException as 错误:
            记录.错误=错误#留给等 done 的调用方
        完成.set()#无论成败都唤醒
    工作=线程(target=盯退出,daemon=True)
    工作.start()
    return 记录

class Linux终端范围启动:
    '精确一次性 scope/引导的 Linux PTY 调用与所有者'
    def __init__(自身,命令:str,参数:list,工作目录:str,环境:进程环境,绑定所有者:可调用,结算结局:可调用,清理:可调用):
        '记下调用事实与所有权回调'
        自身.command=命令#命令；线侧字段
        自身.args=参数
        自身.cwd=工作目录
        自身.env=环境
        自身.绑定所有者=绑定所有者
        自身.结算结局=结算结局
        自身.清理=清理

class 受管进程启动:
    '公共 stdio 与结果生命周期消费的平台启动事实'
    def __init__(自身,标准输入:object,标准输出:object,标准错误:object,直接结局:object,所有者:object,控制:object=None):
        '记下管道、直接结局、所有者与可选控制管'
        自身.标准输入=标准输入
        自身.标准输出=标准输出
        自身.标准错误=标准错误
        自身.直接结局=直接结局#done 为 Event，退出事实在退出事实[0]
        自身.直接=直接结局#绑定受管进程按这个名字读结局，与直接结局是同一份记录
        自身.所有者=所有者
        自身.控制=控制

def 准备Linux终端范围(规格:终端启动规格,目标环境:进程环境,内部:dict|None=None)->Linux终端范围启动:
    '用同一启动请求与引导核心准备一个 Linux PTY scope'
    if 内部 is None:
        内部={}
    调用=内部['runnerInvocation'] if 'runnerInvocation' in 内部 and 内部['runnerInvocation'] is not None else Linux范围工具.解析Runner调用()
    文件=Linux范围工具.创建Linux启动文件({'cwd':规格.工作目录,'env':目标环境.转字典()})
    启动=Linux范围启动(文件,'terminal')
    单元基=Linux范围工具.单元词干('dsh-terminal')
    def 绑定所有者(直接:直接范围)->Systemd范围所有者:
        '绑到 systemd scope 所有者'
        return Systemd范围所有者(f'{单元基}.scope',启动,直接,Linux范围工具.获取内部(内部,'systemctl','systemctl'),Linux范围工具.获取内部(内部,'spawnSync',同步跑),Linux范围工具.获取内部(内部,'systemctlQuery',Linux范围工具.查询systemctl),Linux范围工具.获取内部(内部,'sleep',Linux范围工具.可中止睡眠))
    def 结算(结局:退出事实)->退出事实:
        '委托启动结算'
        return 启动.结算结局(结局)
    def 清理():
        '清理启动文件'
        Linux范围工具.清理Linux启动文件(文件)
    return Linux终端范围启动(Linux范围工具.获取内部(内部,'systemdRun','systemd-run'),Linux范围工具.范围参数(单元基,调用,规格.参数),os.getcwd(),Linux范围工具.runner环境(文件['requestPath'],调用),绑定所有者,结算,清理)

def 启动Linux范围(规格:启动规格,目标环境:进程环境,内部:dict|None=None)->受管进程启动:
    '在瞬态用户 scope 内启动一个普通目标'
    #写启动请求；有控制管时把要求记进请求
    if 内部 is None:
        内部={}
    调用=内部['runnerInvocation'] if 'runnerInvocation' in 内部 and 内部['runnerInvocation'] is not None else Linux范围工具.解析Runner调用()
    控制请求=规格.标准流.控制
    请求={'cwd':规格.工作目录,'env':目标环境.转字典()}
    if 控制请求 is not None:
        请求['control']=控制请求
    文件=Linux范围工具.创建Linux启动文件(请求)
    启动=Linux范围启动(文件,'subprocess')
    单元基=Linux范围工具.单元词干('dsh-subprocess')
    标准输入处置,标准输出处置,标准错误处置=runner标准流(规格)
    派生=Linux范围工具.获取内部(内部,'spawn',None)
    #在 scope 里拉起目标。失败删掉启动文件；控制管把子端 dup 到 fd 7
    try:
        if 派生 is not None:
            孩子=派生(Linux范围工具.获取内部(内部,'systemdRun','systemd-run'),Linux范围工具.范围参数(单元基,调用,规格.参数))
        else:
            启动参数={'args':[Linux范围工具.获取内部(内部,'systemdRun','systemd-run')]+Linux范围工具.范围参数(单元基,调用,规格.参数),'cwd':os.getcwd(),'env':Linux范围工具.runner环境(文件['requestPath'],调用),'stdin':标准输入处置,'stdout':标准输出处置,'stderr':标准错误处置,'start_new_session':True}
            if 控制请求=='pipe':
                控制父,控制子=socket.socketpair()
                def 放到控制描述符():
                    '把继承套接字放到保留控制描述符'
                    os.dup2(控制子.fileno(),子进程控制描述符)
                启动参数['pass_fds']=(控制子.fileno(),)
                启动参数['preexec_fn']=放到控制描述符
                孩子=Popen(**启动参数)
                控制子.close()
                孩子.控制=控制父
            else:
                孩子=Popen(**启动参数)
    except BaseException:
        Linux范围工具.清理Linux启动文件(文件)
        raise
    #孩子退出事实与 scope 所有者分开交回
    直接=直接结局(孩子,启动)#直接结局记录。done 是做完才关上的门
    def 是否在运行()->bool:
        'pid 仍在且未退出'
        return 孩子.pid is not None and 孩子.poll() is None
    所有者=Systemd范围所有者(f'{单元基}.scope',启动,直接范围(是否在运行),Linux范围工具.获取内部(内部,'systemctl','systemctl'),Linux范围工具.获取内部(内部,'spawnSync',同步跑),Linux范围工具.获取内部(内部,'systemctlQuery',Linux范围工具.查询systemctl),Linux范围工具.获取内部(内部,'sleep',Linux范围工具.可中止睡眠))
    return 受管进程启动(孩子.stdin,孩子.stdout,孩子.stderr,直接,所有者,控制派生工具.控制管道(孩子,控制请求))
