from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy import os,re,sys,platform as 平台库,stat as 文件状态,subprocess as 标准库子进程
lazy from dataclasses import dataclass as 数据类
lazy from .异常 import 本地子进程错误
同步运行=标准库子进程.run#macOS /bin/ps

数字名模式=re.compile(r'[0-9]+\Z')#pid/tid数字名；ASCII数字且锚在串尾
僵尸态模式=re.compile(r'[ZXx]\Z')#僵尸或死状态
epoll标准输入模式=re.compile(r'^tfd:[ \t]+0\b')#epoll fdinfo 目标fd为0
ps三列模式=re.compile(r'^[ \t]*([0-9]+)[ \t]+([0-9]+)[ \t]+(.+?)[ \t]*\Z')#ps pid ppid lstart

__all__=(#仅中文公开名
    '进程身份','进程检查器内部','解析ProcStat','组内有活成员',
    'Posix进程检查器','Linux进程检查器','Mac进程检查器','创建进程检查器',
)

@数据类(frozen=True)
class 设备状态:
    '一个路径的设备号，以及它是不是字符设备'
    设备号:int
    是字符设备:bool

@数据类(frozen=True)
class 进程状态:
    '一次 stat 或 ps 行。mac 上用不到的栏是 None'
    进程号:int
    父进程号:int
    进程组:object
    会话:object
    状态:object
    终端设备:object
    前台组:object
    启动:object

@数据类(frozen=True)
class 系统调用样本:
    '一个线程当前的系统调用号和前六个参数'
    调用号:int
    参数:list

@数据类(frozen=True)
class 调用号表:
    '某一架构上和等标准输入有关的调用号。缺的包装是 None'
    读调用号:int
    带掩码选择:int#pselect6
    带掩码轮询:int#ppoll
    带掩码epoll等待:int#epoll_pwait
    选择:object=None#select，新架构已移除
    轮询:object=None#poll，新架构已移除
    epoll等待:object=None#epoll_wait，新架构已移除

@数据类(frozen=True)
class 进程表快照:
    'ps 一次读到的行和这次扫描是否完整'
    行列表:list
    完整:bool

class 进程身份:
    'PID 加启动身份，防止复用后误伤'
    def __init__(自身,pid:int,started:str):
        '保存精确身份'
        自身.pid=pid
        自身.started=started#启动时刻（Linux jiffies或macOS lstart）

def 默认读取文件(路径:str)->str:
    '打开路径并读出全部文本'
    return open(路径,'r',encoding='utf-8').read()

def 默认列目录(路径:str)->list:
    '列出目录名'
    return os.listdir(路径)

def 默认读取链接(路径:str)->str:
    '读符号链接目标'
    return os.readlink(路径)

def 默认状态(路径:str)->设备状态:
    '取设备状态'
    信息=os.stat(路径)
    return 设备状态(信息.st_rdev,文件状态.S_ISCHR(信息.st_mode))

def 默认打开(路径:str)->int:
    '只读打开路径'
    return os.open(路径,os.O_RDONLY)

def 默认执行(文件:str,参数:list)->str:
    '同步执行并捕获标准输出文本'
    return 同步运行([文件]+list(参数),check=True,capture_output=True,text=True).stdout

class 进程检查器内部:
    '文件系统与进程表周围的可测试边界'
    def __init__(自身,读文件:可调用|None=None,列目录:可调用|None=None,读链接:可调用|None=None,状态:可调用|None=None,打开:可调用|None=None,读:可调用|None=None,关闭:可调用|None=None,执行:可调用|None=None):
        '构造可测试边界'
        自身.读文件=读文件 if 读文件 is not None else 默认读取文件
        自身.列目录=列目录 if 列目录 is not None else 默认列目录
        自身.读链接=读链接 if 读链接 is not None else 默认读取链接
        自身.状态=状态 if 状态 is not None else 默认状态
        自身.打开=打开 if 打开 is not None else 默认打开
        自身.读=读 if 读 is not None else 自身.默认读取定位
        自身.关闭=关闭 if 关闭 is not None else os.close
        自身.执行=执行 if 执行 is not None else 默认执行

    def 默认读取定位(自身,fd:int,缓冲:bytearray,长度:int,位置:int)->int:
        '把定位读落到 pread 或 lseek+read'
        if hasattr(os,'pread'):
            数据=os.pread(fd,长度,位置)
            缓冲[:len(数据)]=数据
            return len(数据)
        os.lseek(fd,位置,os.SEEK_SET)
        数据=os.read(fd,长度)
        缓冲[:len(数据)]=数据
        return len(数据)

默认内部=进程检查器内部()

def 解析ProcStat(文本:str)->进程状态|None:
    '解析 Linux `/proc/<pid>/stat` 里用到的字段，含括号包裹的 comm 文本；畸形输入为 None'
    开=文本.find('(')
    关=文本.rfind(')')#comm右括号（comm内可含括号）
    if 开<=0 or 关<=开:
        return None
    try:
        pid=int(文本[:开].strip())
    except ValueError:
        return None
    其余=文本[关+2:].strip().split()#括号后的空白分隔字段
    if len(其余)<20:
        return None
    状态=其余[0] if 其余[0] else ''
    try:
        父pid=int(其余[1])
        进程组=int(其余[2])
        会话=int(其余[3])
        终端设备=int(其余[4])
        前台组=int(其余[5])
        启动=其余[19]#starttime
    except ValueError:
        return None
    if len(状态)!=1:
        return None
    return 进程状态(pid,父pid,进程组,会话,状态,终端设备,前台组,启动)

class 进程检查工具:
    'Linux 与 mac 进程表读取辅助'

    @staticmethod
    def 读取LinuxStat(内部:进程检查器内部,pid:int)->进程状态|None:
        '读并解析一个 pid 的 `/proc/<pid>/stat`；不可读当作进程已走'
        try:
            return 解析ProcStat(内部.读文件('/proc/'+str(pid)+'/stat'))
        except OSError:
            return None

    @staticmethod
    def Linux设备号(设备号:int)->int:
        '把有符号 32 位设备号归一成无符号'
        return 设备号&0xFFFFFFFF

    @staticmethod
    def 读取Linux终端设备(内部:进程检查器内部,pid:int,tty设备:object,tid:int|None=None)->int|None:
        '解析 stdin 是否仍是该终端设备；失败则 None'
        终端设备=进程检查工具.Linux设备号(tty设备)
        if 终端设备==0:
            return None
        路径='/proc/'+str(pid)+'/fd/0' if tid is None else '/proc/'+str(pid)+'/task/'+str(tid)+'/fd/0'
        try:
            目标=内部.读链接(路径)
            if 目标=='/dev/tty':
                return 终端设备
            状态=内部.状态(路径)
            if 状态.是字符设备 and 进程检查工具.Linux设备号(状态.设备号)==终端设备:
                return 终端设备
            return None
        except OSError:
            return None

    @staticmethod
    def 数字条目(内部:进程检查器内部,路径:str)->list|None:
        '列目录中的数字名（pid/tid）；读失败返回 None，与空目录区分'
        try:
            return [int(条目) for 条目 in 内部.列目录(路径) if 数字名模式.fullmatch(条目)]
        except (ValueError,OSError):
            return None

    @staticmethod
    def 读取内存(内部:进程检查器内部,pid:int,地址:int,长度:int)->bytes|None:
        '读目标进程地址空间一块；失败则 None'
        fd=None
        try:
            fd=内部.打开('/proc/'+str(pid)+'/mem')
            缓冲=bytearray(长度)
            读出字节=内部.读(fd,缓冲,长度,地址)
            if isinstance(读出字节,bytes):#pread风格直接返回字节
                return 读出字节
            return bytes(缓冲[:读出字节])
        except OSError:
            return None
        finally:
            if fd is not None:
                内部.关闭(fd)

    @staticmethod
    def 静止(状态:object)->bool:
        '僵尸与死状态回答在表里但从不回答仍在跑'
        return 状态 is not None and 僵尸态模式.fullmatch(状态) is not None

    @staticmethod
    def mac进程表(内部:进程检查器内部)->进程表快照:
        '一次 `/bin/ps -axo pid=,ppid=,lstart=` 快照；返回行与完整性'
        文本=内部.执行('/bin/ps',['-axo','pid=,ppid=,lstart='])
        完整=True
        行列表=[]
        for 进程行 in 文本.split('\n'):
            匹配=ps三列模式.match(进程行)
            if 匹配 is None:
                if len(进程行.strip())>0:
                    完整=False
                continue
            行列表.append(进程状态(int(匹配.group(1)),int(匹配.group(2)),None,None,None,None,None,匹配.group(3)))#lstart当启动身份
        return 进程表快照(行列表,完整)

def 组内有活成员(进程组号:int,内部:进程检查器内部|None=None)->bool|None:
    '报告一个 Linux 进程组是否有正在执行的成员。False 表示组里只剩僵尸/死条目；None 表示进程表无法证明'
    if 内部 is None:
        内部=默认内部
    try:
        条目列表=内部.列目录('/proc')
    except OSError:
        return None
    见过=False
    for 条目 in 条目列表:
        if not 数字名模式.fullmatch(条目):
            continue
        状态行=进程检查工具.读取LinuxStat(内部,int(条目))
        if 状态行 is None or 状态行.进程组!=进程组号:
            continue
        见过=True
        if not 僵尸态模式.fullmatch(状态行.状态):
            return True
    return False if 见过 else None

def 读取系统调用(内部:进程检查器内部,pid:int,tid:int)->系统调用样本|None:
    '读 `/proc/<pid>/task/<tid>/syscall`；失败或用户态则 None'
    try:
        文本=内部.读文件('/proc/'+str(pid)+'/task/'+str(tid)+'/syscall').strip()
        if 文本=='running' or 文本.startswith('-1 '):#不在内核或无法采样
            return None
        字段=文本.split()
        调用号=int(字段[0])
        参数=[]
        for 参数段 in 字段[1:7]:
            参数.append(int(参数段,16))#十六进制参数
        return 系统调用样本(调用号,参数)
    except (ValueError,OSError):
        return None

def fd集含标准输入(内部:进程检查器内部,pid:int,地址:int)->bool:
    'select 的 readfds 最低位是否表示 stdin'
    if 地址==0:
        return False
    内存=进程检查工具.读取内存(内部,pid,地址,8)
    if 内存 is None or len(内存)==0:
        return False
    return 内存[0]%2==1#最低位是stdin

def poll含标准输入(内部:进程检查器内部,pid:int,地址:int,数量:int)->bool:
    'pollfd 数组是否在等 stdin（fd=0 且 POLLIN）'
    if 地址==0 or 数量<=0:
        return False
    内存=进程检查工具.读取内存(内部,pid,地址,min(数量,1024)*8)#最多看1024项
    if 内存 is None:
        return False
    偏移=0
    while 偏移+8<=len(内存):#每项8字节：fd+events+revents
        fd=int.from_bytes(内存[偏移:偏移+4],'little',signed=True)#fd小端
        事件=int.from_bytes(内存[偏移+4:偏移+6],'little',signed=True)#events小端
        if fd==0 and (事件&0x001)!=0:#fd0+POLLIN
            return True
        偏移+=8
    return False

def epoll含标准输入(内部:进程检查器内部,pid:int,tid:int,epollfd:int)->bool:
    'epoll 实例的 fdinfo 是否登记了目标 fd 0'
    try:
        文本=内部.读文件('/proc/'+str(pid)+'/task/'+str(tid)+'/fdinfo/'+str(epollfd))
        for 信息行 in 文本.split('\n'):
            if epoll标准输入模式.match(信息行.strip()):
                return True
        return False
    except OSError:
        return False

系统调用表={#按arch的与stdin等待相关的调用号。同号的两份是不同对象，备选表按身份去重
    'x64':调用号表(0,270,271,281,23,7,232),#x86_64
    'x86_64':调用号表(0,270,271,281,23,7,232),#别名
    'arm64':调用号表(63,72,73,22),#aarch64无select/poll/epoll_wait包装
    'aarch64':调用号表(63,72,73,22),#别名
}

支持的系统调用表=list({id(调用表):调用表 for 调用表 in 系统调用表.values()}.values())#去重后的表清单

def Linux系统调用表(架构:str)->list|None:
    '本 arch 主表优先，其余已支持表作备选'
    if 架构 not in 系统调用表:
        return None
    主表=系统调用表[架构]
    return [主表]+[调用表 for 调用表 in 支持的系统调用表 if 调用表 is not 主表]

def 系统调用在等标准输入(内部:进程检查器内部,pid:int,tid:int,系统调用:系统调用样本,表列表:list)->bool:
    '当前 syscall 是否在等 fd 0'
    参数=系统调用.参数
    a0=参数[0] if len(参数)>0 else 0
    a1=参数[1] if len(参数)>1 else 0
    a2=参数[2] if len(参数)>2 else 0
    for 调用表 in 表列表:
        if 系统调用.调用号==调用表.读调用号:
            return a0==0
        if 系统调用.调用号==调用表.选择 or 系统调用.调用号==调用表.带掩码选择:
            return a0>=1 and fd集含标准输入(内部,pid,a1)
        if 系统调用.调用号==调用表.轮询 or 系统调用.调用号==调用表.带掩码轮询:
            return a1>=1 and poll含标准输入(内部,pid,a0,a1)
        if 系统调用.调用号==调用表.epoll等待 or 系统调用.调用号==调用表.带掩码epoll等待:
            return a2>=1 and epoll含标准输入(内部,pid,tid,a0)
    return False

def 建进程树(条目列表:list,根pid:int)->list:
    '从带父指针的条目建后序进程树'
    按pid={条目.进程号:条目 for 条目 in 条目列表}
    if 根pid not in 按pid:
        return []
    根条目=按pid[根pid]
    按父={}
    for 条目 in 条目列表:
        if 条目.父进程号 not in 按父:
            孩子列表=[]
            按父[条目.父进程号]=孩子列表
        else:
            孩子列表=按父[条目.父进程号]
        孩子列表.append(条目)
    走过的进程=set()
    结果=[]
    def 访问(条目:进程状态):
        '先孩子再自己'
        if 条目.进程号 in 走过的进程:
            return
        走过的进程.add(条目.进程号)
        for 孩子 in 按父.get(条目.进程号,[]):
            访问(孩子)
        结果.append(进程身份(条目.进程号,条目.启动))
    访问(根条目)
    return 结果

class Posix进程快照:
    '一次进程表观察；complete 表示扫描是否未漏不可读行'
    def __init__(自身,行列表:list,完整:bool):
        '保存行与完整性'
        自身._行列表=行列表
        自身.complete=完整
        自身._按pid={进程行.进程号:进程行 for 进程行 in 行列表}

    def 树(自身,根pid:int)->list:
        '观察到的根与子孙，孩子在前'
        return 建进程树(自身._行列表,根pid)

    def 会话(自身,会话号:object)->list:
        '观察到的会话成员；表省略会话 id 时为空'
        return [进程身份(进程行.进程号,进程行.启动) for 进程行 in 自身._行列表 if 进程行.会话==会话号]

    def 存活(自身,身份:进程身份)->bool:
        '该精确身份当时是否为非静止进程'
        进程行=自身._按pid.get(身份.pid)
        return 进程行 is not None and 进程行.启动==身份.started and not 进程检查工具.静止(进程行.状态)

class Posix进程检查器:
    'POSIX 共用；子类补平台前台/快照/存活'
    def __init__(自身,内部:进程检查器内部):
        '保存 internals'
        自身.内部=内部

    def 前台进程组(自身,命令解释器进程标识:int)->int|None:
        '平台前台 pgid'
        raise NotImplementedError('foregroundPgid')

    def 是否在等标准输入(自身,进程组号:int,命令解释器进程标识:int)->bool:
        '平台 stdin 等待'
        raise NotImplementedError('isStdinWaiting')

    def 快照(自身)->Posix进程快照:
        '平台共享快照'
        raise NotImplementedError('snapshot')

    def 是否存活(自身,身份:进程身份)->bool:
        '平台存活'
        raise NotImplementedError('isAlive')

class Linux进程检查器(Posix进程检查器):
    'Linux：经 `/proc` 做前台、stdin 等待、快照与存活检查'
    def __init__(自身,架构:str,内部:进程检查器内部):
        '交给 POSIX 基类并保存架构'
        super().__init__(内部)
        自身.架构=架构

    def 前台进程组(自身,命令解释器进程标识:int)->int|None:
        'shell 的 tpgid；≤0 表示无前台'
        状态行=进程检查工具.读取LinuxStat(自身.内部,命令解释器进程标识)
        if 状态行 is None:
            return None
        前台组=状态行.前台组
        return 前台组 if 前台组>0 else None

    def 是否在等标准输入(自身,进程组号:int,命令解释器进程标识:int)->bool:
        '组内是否有线程在等 shell 终端 stdin'
        表列表=Linux系统调用表(自身.架构)
        if 表列表 is None:
            return False
        壳=进程检查工具.读取LinuxStat(自身.内部,命令解释器进程标识)
        if 壳 is None:
            return False
        终端设备=进程检查工具.读取Linux终端设备(自身.内部,命令解释器进程标识,壳.终端设备)
        if 终端设备 is None:
            return False
        进程列表=进程检查工具.数字条目(自身.内部,'/proc')
        if 进程列表 is None:
            return False
        for pid in 进程列表:
            状态行=进程检查工具.读取LinuxStat(自身.内部,pid)
            if 状态行 is None or 状态行.进程组!=进程组号:
                continue
            线程列表=进程检查工具.数字条目(自身.内部,'/proc/'+str(pid)+'/task')
            if 线程列表 is None:
                continue
            for tid in 线程列表:
                调用=读取系统调用(自身.内部,pid,tid)
                if 调用 is not None and 系统调用在等标准输入(自身.内部,pid,tid,调用,表列表) and 进程检查工具.读取Linux终端设备(自身.内部,pid,状态行.终端设备,tid)==终端设备:
                    return True
        return False

    def 是否存活(自身,身份:进程身份)->bool:
        '启动时刻匹配且非僵尸/死'
        状态行=进程检查工具.读取LinuxStat(自身.内部,身份.pid)
        if 状态行 is None:
            return False
        return 状态行.启动==身份.started and not 进程检查工具.静止(状态行.状态)

    def 快照(自身)->Posix进程快照:
        '一次 `/proc` 快照；目录不可读则抛错'
        进程列表=进程检查工具.数字条目(自身.内部,'/proc')
        if 进程列表 is None:
            raise 本地子进程错误('无法检查进程：/proc 目录不可读')
        完整=True
        行列表=[]
        for pid in 进程列表:
            状态行=进程检查工具.读取LinuxStat(自身.内部,pid)
            if 状态行 is None:
                完整=False
                continue
            行列表.append(状态行)
        return Posix进程快照(行列表,完整)

class Mac进程检查器(Posix进程检查器):
    'macOS：经 `/bin/ps` 做前台、快照与存活检查；不采样 syscall'
    def 前台进程组(自身,命令解释器进程标识:int)->int|None:
        '`ps -o tpgid=`；≤0 或非整数则无前台'
        try:
            前台组号=int(自身.内部.执行('/bin/ps',['-o','tpgid=','-p',str(命令解释器进程标识)]).strip())
            return 前台组号 if 前台组号>0 else None
        except (ValueError,OSError,标准库子进程.CalledProcessError):
            return None

    def 是否在等标准输入(自身,进程组号:int,命令解释器进程标识:int)->bool:
        'macOS 不采样 syscall，无法判断则不当作在等'
        return False

    def 是否存活(自身,身份:进程身份)->bool:
        'ps 表里仍有同一 pid+lstart'
        for 条目 in 进程检查工具.mac进程表(自身.内部).行列表:
            if 条目.进程号==身份.pid and 条目.启动==身份.started:
                return True
        return False

    def 快照(自身)->Posix进程快照:
        '一次 ps 快照'
        表=进程检查工具.mac进程表(自身.内部)
        return Posix进程快照(表.行列表,表.完整)

class 节点平台工具:
    '把 sys.platform 粗映射到 Node 平台名'

    @staticmethod
    def 节点平台()->str:
        '把 sys.platform 粗映射到 Node 平台名'
        平台名=sys.platform
        if 平台名=='win32':
            return 'win32'
        if 平台名=='darwin':
            return 'darwin'
        if 平台名.startswith('linux'):
            return 'linux'
        return 平台名

def 机器架构()->str:
    '把本机 machine 粗映射到 Node arch 名'
    机器=平台库.machine().lower()
    if 机器 in ('x86_64','amd64'):
        return 'x64'
    if 机器 in ('aarch64','arm64'):
        return 'arm64'
    return 机器

def 创建进程检查器(平台:str|None=None,架构:str|None=None,内部:进程检查器内部|None=None)->Linux进程检查器|Mac进程检查器:
    '创建受支持平台的检查器，或在插件加载时失败'
    if 平台 is None:
        平台=节点平台工具.节点平台()
    if 架构 is None:
        架构=机器架构()
    if 内部 is None:
        内部=默认内部
    if 平台=='linux':
        return Linux进程检查器(架构,内部)
    if 平台=='darwin':
        return Mac进程检查器(内部)
    raise 本地子进程错误('subprocess-local：平台 '+str(平台)+' 不支持终端检查')
