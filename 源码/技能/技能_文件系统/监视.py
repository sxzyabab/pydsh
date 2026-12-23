'技能根的宿主监视：原生目录事件或轮询，根缺失时盯祖先'
from __future__ import annotations
import os,stat,threading,time
from collections.abc import Callable as 可调用
from dataclasses import dataclass as 数据类
from dataclasses import replace as 替换
from typing import TYPE_CHECKING as 仅类型检查
from ...基础设施.通用工具 import 重载运算符
from .发现 import 规范化监视路径,校验正整数,错误消息,是否缺失路径错误
from .异常 import 技能文件系统错误
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from .发现 import 技能根

__all__=[
    '默认监视稳定阈值毫秒','默认监视轮询间隔毫秒','默认监视项目上限',
    '监视配置','技能根监视','解析监视配置',
]

默认监视稳定阈值毫秒=200
默认监视轮询间隔毫秒=100
默认监视项目上限=128

@数据类
class 监视配置:
    '已经校验过的监视参数'
    是否开监视:bool
    用轮询:bool
    稳定毫秒:int
    探测毫秒:int
    项目上限:int
    跟随:bool

@数据类
class 监视模式:
    '根还在则盯根，否则盯祖先的下一截'
    种类:str
    锚点:str
    下一路径:str=None

    @重载运算符('==')
    def 相同(自身,另一:监视模式)->bool:
        '两次探测是不是同一种盯法'
        if 自身.种类!=另一.种类 or 自身.锚点!=另一.锚点:
            return False
        if 自身.种类=='root':
            return True
        return 另一.种类=='ancestor' and 自身.下一路径==另一.下一路径

@数据类
class 根监视状态:
    '一个技能根的所有者和当前句柄'
    技能根:object
    所有者:object=None
    监视器:object=None
    打开中:object=None
    不健康:bool=True

    def __post_init__(自身):
        '所有者缺省是空集合'
        if 自身.所有者 is None:
            自身.所有者=set()

@数据类
class 监视句柄:
    '一次打开的模式和关闭动作'
    模式:object
    关闭:object
    监视器:object=None

def 解析监视配置(配置:dict)->监视配置:
    '解析并校验监视配置。配置是 dict'
    稳定阈值毫秒=配置['watchStabilityThresholdMs'] if 'watchStabilityThresholdMs' in 配置 else None
    if 稳定阈值毫秒 is None:
        稳定阈值毫秒=默认监视稳定阈值毫秒
    探测间隔毫秒=配置['watchPollIntervalMs'] if 'watchPollIntervalMs' in 配置 else None
    if 探测间隔毫秒 is None:
        探测间隔毫秒=默认监视轮询间隔毫秒
    项目上限=配置['watchMaxProjects'] if 'watchMaxProjects' in 配置 else None
    if 项目上限 is None:
        项目上限=默认监视项目上限
    校验正整数('watchStabilityThresholdMs',稳定阈值毫秒)
    校验正整数('watchPollIntervalMs',探测间隔毫秒)
    校验正整数('watchMaxProjects',项目上限)
    开监视=配置['watch'] if 'watch' in 配置 else None
    if 开监视 is None:
        开监视=True
    用轮询=配置['watchUsePolling'] if 'watchUsePolling' in 配置 else None
    if 用轮询 is None:
        用轮询=False#省略时走原生事件
    跟随=配置['watchFollowSymlinks'] if 'watchFollowSymlinks' in 配置 else None
    if 跟随 is None:
        跟随=True
    return 监视配置(开监视,用轮询,稳定阈值毫秒,探测间隔毫秒,项目上限,跟随)

def 解析根监视模式(技能根:str,跟随符号链接:bool)->监视模式:
    '根存在则 root，否则祖先'
    候选=技能根
    while True:
        try:
            信息=os.stat(候选)
            if stat.S_ISDIR(信息.st_mode):
                保住根链接=候选==技能根 and (not 跟随符号链接) and stat.S_ISLNK(os.lstat(候选).st_mode)
                if 保住根链接:#不跟随时盯链接节点本身，abspath 不会把目标展开
                    锚点=os.path.abspath(候选)
                else:
                    锚点=规范化监视路径(候选)
                if 候选==技能根:
                    return 监视模式('root',锚点)
                try:
                    相对=os.path.relpath(技能根,候选)
                except ValueError:#不在同一盘时 relpath 抛，只能当根盯
                    return 监视模式('root',锚点)
                第一段=相对.split(os.sep)[0] if 相对 not in ('','.') else ''
                if 第一段=='' or 第一段 is None:
                    return 监视模式('root',锚点)
                return 监视模式('ancestor',锚点,os.path.join(锚点,第一段))
        except OSError as 错误:
            if not 是否缺失路径错误(错误):
                raise 错误
        父路径=os.path.dirname(候选)
        if 父路径==候选:#已经走到文件系统根，改盯原路径出现
            return 监视模式('ancestor',候选,技能根)
        候选=父路径

def 包含段(技能根:str,路径:str)->list|None:
    'path 相对 root 的段，越界则 None'
    try:
        相对=os.path.relpath(路径,技能根)
    except ValueError:#不同盘时 relpath 抛，算越界
        return None
    if 相对=='' or 相对=='.':
        return []
    if 相对=='..' or 相对.startswith('..'+os.sep) or os.path.isabs(相对):
        return None
    return 相对.split(os.sep)

def 是否相关监视事件(技能根:技能根,事件:str,路径:str)->bool:
    '事件是否可能改变技能目录'
    段列表=包含段(技能根.路径,路径)
    if 段列表 is None:
        return False
    if len(段列表)==0:
        return 事件=='addDir' or 事件=='unlinkDir'
    if 技能根.跳过系统 and 段列表[0]=='.system':
        return False
    if len(段列表)==1:
        if 事件=='addDir' or 事件=='unlinkDir':
            return True
        return 段列表[0].endswith('.md')
    return len(段列表)==2 and 段列表[1]=='SKILL.md' and 事件!='addDir' and 事件!='unlinkDir'

def 是否潜在技能路径(技能根:技能根,路径:str)->bool:
    '宿主变更路径是否可能是技能'
    段列表=包含段(技能根.路径,路径)
    if 段列表 is None or len(段列表)==0 or len(段列表)>2:
        return False
    if 技能根.跳过系统 and 段列表[0]=='.system':
        return False
    if len(段列表)==1:
        return 段列表[0].endswith('.md')
    return 段列表[1]=='SKILL.md'

class 监视打开:
    '一次监视器打开的结算'
    def __init__(自身):
        '事件未置位，错误为空'
        自身.事件=threading.Event()
        自身.错误=None

def 等待监视器打开(打开:监视打开|None):
    '等打开结束。失败留在结果里，不往上抛。打开是一次结果或 None'
    if 打开 is None:
        return
    打开.事件.wait()

class 祖先路径监视器:
    '轮询下一路径出现，不拖住进程'
    def __init__(自身,路径:str,间隔毫秒:int,回调:可调用):
        '用路径、轮询间隔与变化回调构造监视器'
        自身.路径=路径
        自身.间隔毫秒=间隔毫秒
        自身.回调=回调
        自身.停止标志=threading.Event()
        自身.监视线程=threading.Thread(target=自身.执行监视)
        自身.监视线程.daemon=True#守护线程，拆进程时不等它
        自身.监视线程.start()
    def 关闭(自身):
        '停止接事件并等待监视线程退出'
        自身.停止标志.set()
        if 自身.监视线程.is_alive() and threading.current_thread() is not 自身.监视线程:#不能 join 自己
            自身.监视线程.join()
    def 快照(自身)->tuple:
        '读取目标的存在性、mtime、大小与模式；缺席为 missing'
        try:
            信息=os.stat(自身.路径)
            return ('exists',信息.st_mtime_ns,信息.st_size,信息.st_mode)
        except OSError:
            return ('missing',None,None,None)
    def 执行监视(自身):
        '初扫不回调；之后 stat 变化则通知'
        上次=自身.快照()
        while not 自身.停止标志.is_set():
            间隔=max(float(自身.间隔毫秒),1.0)/1000.0#Wait 的下限是 1 毫秒
            if 自身.停止标志.wait(间隔):
                break
            现在=自身.快照()
            if 现在==上次:
                continue
            上次=现在
            自身.回调()

def 建原生目录等待(路径:str)->_Windows目录等待|_Linux目录等待|None:
    '打开非轮询目录事件等待；不支持的平台返回 None'
    系统=os.name
    if 系统=='nt':
        return _Windows目录等待(路径)
    if 系统=='posix':
        try:
            return _Linux目录等待(路径)
        except (AttributeError,OSError,ImportError):#没有 inotify 或权限不够时，调用方改用间隔等待
            return None
    return None

class _Windows目录等待:
    'Windows 目录事件。bWatchSubtree 盖住 depth 1'
    def __init__(自身,路径:str):
        '打开可列目录句柄并准备重叠 I/O'
        import ctypes
        from ctypes import wintypes
        自身.ctypes模块=ctypes
        内核=ctypes.WinDLL('kernel32',use_last_error=True)
        自身.内核=内核
        通用读=0x80000000#GENERIC_READ
        文件列目录=0x0001#FILE_LIST_DIRECTORY
        共享读=0x00000001#FILE_SHARE_READ
        共享写=0x00000002#FILE_SHARE_WRITE
        共享删=0x00000004#FILE_SHARE_DELETE
        打开已有=3#OPEN_EXISTING
        备份语义=0x02000000#FILE_FLAG_BACKUP_SEMANTICS
        重叠标志=0x40000000#FILE_FLAG_OVERLAPPED
        无效=wintypes.HANDLE(-1).value#INVALID_HANDLE_VALUE
        句柄=内核.CreateFileW(路径,文件列目录,共享读|共享写|共享删,None,打开已有,备份语义|重叠标志,None)
        if 句柄==无效 or 句柄 is None:
            raise OSError(ctypes.get_last_error(),'监视根 CreateFileW 失败')
        自身.目录句柄=句柄
        自身.通知缓冲=ctypes.create_string_buffer(65536)
        类重叠=type('OVERLAPPED',(ctypes.Structure,),{'_fields_':[('Internal',ctypes.c_ulonglong),('InternalHigh',ctypes.c_ulonglong),('Offset',wintypes.DWORD),('OffsetHigh',wintypes.DWORD),('hEvent',wintypes.HANDLE)]})
        自身.重叠结构=类重叠()
        自身.等待句柄=内核.CreateEventW(None,True,False,None)#手动复位，好让超时后还能再等
        if not 自身.等待句柄:
            内核.CloseHandle(句柄)
            raise OSError(ctypes.get_last_error(),'CreateEventW 失败')
        自身.重叠结构.hEvent=自身.等待句柄
        自身.监视掩码=0x00000001|0x00000002|0x00000004|0x00000008|0x00000010|0x00000040#名/目录/属性/大小/写入/创建
        自身.已关闭=False
    def 等待(自身,超时秒:float)->bool:
        '有变化返回 True，超时返回 False；拆除中返回 False'
        if 自身.已关闭:
            return False
        ctypes=自身.ctypes模块
        内核=自身.内核
        字节数=ctypes.c_ulong(0)
        内核.ResetEvent(自身.等待句柄)
        成功=内核.ReadDirectoryChangesW(自身.目录句柄,自身.通知缓冲,len(自身.通知缓冲),True,自身.监视掩码,ctypes.byref(字节数),ctypes.byref(自身.重叠结构),None)
        if not 成功:
            错=ctypes.get_last_error()
            if 错==997:#ERROR_IO_PENDING 表示异步读已经挂上
                pass
            else:
                raise OSError(错,'ReadDirectoryChangesW 失败')
        等待毫秒=max(int(超时秒*1000),1)
        结果=内核.WaitForSingleObject(自身.等待句柄,等待毫秒)
        if 结果==0:#WAIT_OBJECT_0
            内核.GetOverlappedResult(自身.目录句柄,ctypes.byref(自身.重叠结构),ctypes.byref(字节数),False)
            return True
        if 结果==0x00000102:#WAIT_TIMEOUT
            内核.CancelIoEx(自身.目录句柄,ctypes.byref(自身.重叠结构))
            return False
        return False
    def 关闭(自身):
        '取消挂起 I/O 并关闭句柄'
        if 自身.已关闭:
            return
        自身.已关闭=True
        内核=自身.内核
        try:
            内核.CancelIoEx(自身.目录句柄,None)
        except OSError:#ctypes 没挂 errcheck 时这里进不来，留着是拆卸收容
            pass
        内核.CloseHandle(自身.目录句柄)
        内核.CloseHandle(自身.等待句柄)

class _Linux目录等待:
    'Linux inotify，监视根和直接子目录'
    def __init__(自身,路径:str):
        '打开 inotify 并监视根与现有子目录'
        import ctypes,select
        自身.ctypes模块=ctypes
        自身.select模块=select
        自身.根路径=路径
        try:#glibc 的 soname 优先，失败再退到进程已加载的 libc
            libc=ctypes.CDLL('libc.so.6',use_errno=True)
        except OSError:
            libc=ctypes.CDLL(None,use_errno=True)
        自身.libc模块=libc
        IN_CLOEXEC=0x80000#close-on-exec
        IN_NONBLOCK=0x800#非阻塞
        自身.监视掩码=0x00000100|0x00000200|0x00000002|0x00000040|0x00000080|0x00000004|0x00000400|0x00000800#CREATE/DELETE/MODIFY/MOVED_FROM/MOVED_TO/ATTRIB/DELETE_SELF/MOVE_SELF
        自身.通知fd=libc.inotify_init1(IN_CLOEXEC|IN_NONBLOCK)
        if 自身.通知fd<0:
            raise OSError(ctypes.get_errno(),'inotify_init1 失败')
        自身.监视表={}#wd 到路径
        自身.已关闭=False
        自身.加监视(路径)
        自身.刷新子目录()
    def 加监视(自身,目标:str):
        '为路径加监视；已存在则刷新掩码'
        if 自身.已关闭:
            return
        wd=自身.libc模块.inotify_add_watch(自身.通知fd,os.fsencode(目标),自身.监视掩码)
        if wd<0:#子项可能在列目录和加监视之间消失
            return
        自身.监视表[wd]=目标
    def 刷新子目录(自身):
        '根下现有子目录都挂上 inotify'
        try:
            for 子项名 in os.listdir(自身.根路径):
                子=os.path.join(自身.根路径,子项名)
                try:
                    if os.path.isdir(子):
                        自身.加监视(子)
                except OSError:
                    continue
        except OSError:
            return
    def 等待(自身,超时秒:float)->bool:
        '有变化返回 True，超时返回 False'
        if 自身.已关闭:
            return False
        可读,_,_=自身.select模块.select([自身.通知fd],[],[],max(超时秒,0.001))#超时为 0 时 select 会忙等
        if len(可读)==0:
            return False
        try:
            while True:
                块=os.read(自身.通知fd,4096)
                if len(块)==0:
                    break
        except BlockingIOError:
            pass
        except OSError:
            return False
        自身.刷新子目录()#新建的子目录要补上监视，否则包内 SKILL.md 看不到
        return True
    def 关闭(自身):
        '关闭 inotify fd'
        if 自身.已关闭:
            return
        自身.已关闭=True
        try:
            os.close(自身.通知fd)
        except OSError:
            pass

class 根目录监视器:
    '忽略初扫，depth 止于 1。usePolling 切换后端'
    def __init__(自身,路径:str,稳定毫秒:int,轮询毫秒:int,跟随符号链接:bool,用轮询:bool=False):
        '记下监视路径、落定期窗口与是否强制轮询'
        自身.路径=路径
        自身.稳定毫秒=稳定毫秒
        自身.轮询毫秒=轮询毫秒
        自身.跟随符号链接=跟随符号链接
        自身.用轮询=用轮询#假时要原生；原生打不开也不把这个标志改成真
        自身.监听={'ready':[],'error':[],'add':[],'addDir':[],'change':[],'unlink':[],'unlinkDir':[]}
        自身.停止=threading.Event()
        自身.线程=None
        自身.原生等待=None
    def on(自身,事件:str,回调:可调用)->根目录监视器:
        '登记一个监视事件回调'
        自身.监听[事件].append(回调)
        return 自身
    def 启动(自身):
        '启动监视线程'
        if 自身.用轮询 is False:
            try:
                自身.原生等待=建原生目录等待(自身.路径)
            except OSError:
                自身.原生等待=None
        自身.线程=threading.Thread(target=自身.循环)
        自身.线程.daemon=True
        自身.线程.start()
    def 关闭(自身):
        '停止监视并等待线程退出'
        自身.停止.set()
        原生=自身.原生等待
        自身.原生等待=None
        if 原生 is not None:
            try:
                原生.关闭()
            except OSError:
                pass
        if 自身.线程 is not None and 自身.线程.is_alive() and threading.current_thread() is not 自身.线程:#不能 join 自己
            自身.线程.join()
    def 发出(自身,事件:str,*位置参数:object):
        '同步调用该事件的全部回调'
        for 回调 in list(自身.监听[事件]):
            回调(*位置参数)
    def 等下一拍(自身):
        'usePolling 时睡间隔；否则等原生目录事件（不可用则退回间隔）'
        间隔秒=max(自身.轮询毫秒,1)/1000.0
        if 自身.用轮询 or 自身.原生等待 is None:
            自身.停止.wait(间隔秒)
            return
        try:
            自身.原生等待.等待(间隔秒)#有事件或超时都回到拍快照，不在这里分叉
        except OSError as 错误:
            自身.发出('error',错误)
            自身.停止.wait(间隔秒)#失败后先睡一拍，避免紧自旋
    def 拍快照(自身)->dict|None:
        '根与直接子项以及子目录内文件的存在性签名；根缺失则为 None'
        锚点=自身.路径
        跟随=自身.跟随符号链接
        try:
            根信息=os.stat(锚点) if 跟随 else os.lstat(锚点)
        except OSError as 错误:
            if 是否缺失路径错误(错误):
                return None
            raise 错误
        if not stat.S_ISDIR(根信息.st_mode):
            return None
        结果={os.path.abspath(锚点):('directory',根信息.st_mtime_ns,根信息.st_size)}
        try:
            扫描=os.scandir(锚点)
        except OSError as 错误:
            if 是否缺失路径错误(错误):
                return None
            raise 错误

        #直接子项收成签名；目录包再看一层文件，包内目录不再往下
        for 条目 in 扫描:
            子路径=os.path.join(锚点,条目.name)
            绝对=os.path.abspath(子路径)
            try:
                信息=os.stat(子路径) if 跟随 else os.lstat(子路径)
            except OSError as 错误:
                if 是否缺失路径错误(错误):#扫描途中消失则跳过，其它错误照抛
                    continue
                raise 错误
            if stat.S_ISDIR(信息.st_mode):
                结果[绝对]=('directory',信息.st_mtime_ns,信息.st_size)
                try:
                    内扫描=os.scandir(子路径)
                except OSError as 错误:
                    if 是否缺失路径错误(错误):
                        continue
                    raise 错误
                for 内条目 in 内扫描:
                    内路径=os.path.join(子路径,内条目.name)
                    内绝对=os.path.abspath(内路径)
                    try:
                        内信息=os.stat(内路径) if 跟随 else os.lstat(内路径)
                    except OSError as 错误:
                        if 是否缺失路径错误(错误):
                            continue
                        raise 错误
                    if stat.S_ISDIR(内信息.st_mode):
                        continue
                    结果[内绝对]=('file',内信息.st_mtime_ns,内信息.st_size)
            elif stat.S_ISREG(信息.st_mode):
                结果[绝对]=('file',信息.st_mtime_ns,信息.st_size)
        return 结果
    def 发出差异(自身,旧:dict|None,新:dict|None):
        '把两次快照收成 add/addDir/change/unlink/unlinkDir'
        if 旧 is None and 新 is None:
            return
        #根消失时先报根目录，再报当时还在的子项
        if 新 is None:
            自身.发出('unlinkDir',自身.路径)
            if 旧 is None:
                return
            根绝对=os.path.abspath(自身.路径)
            for 路径 in 旧:
                if 路径==根绝对:
                    continue
                if 旧[路径][0]=='directory':
                    自身.发出('unlinkDir',路径)
                else:
                    自身.发出('unlink',路径)
            return
        if 旧 is None:
            旧={}
        旧键=set(旧.keys())
        新键=set(新.keys())
        for 路径 in 旧键-新键:
            if 旧[路径][0]=='directory':
                自身.发出('unlinkDir',路径)
            else:
                自身.发出('unlink',路径)
        for 路径 in 新键-旧键:
            if 新[路径][0]=='directory':
                自身.发出('addDir',路径)
            else:
                自身.发出('add',路径)
        for 路径 in 旧键&新键:
            if 旧[路径]!=新[路径]:
                自身.发出('change',路径)
    def 循环(自身):
        '忽略初始签名，就绪后把落定的外部改动发成类型化事件'
        try:
            最新快照=自身.拍快照()
            观察中=最新快照
            待定时刻=0
            有待定=False
            自身.发出('ready')
            while not 自身.停止.is_set():
                自身.等下一拍()
                if 自身.停止.is_set():
                    return
                try:
                    现在=自身.拍快照()
                except OSError as 错误:
                    自身.发出('error',错误)
                    continue
                此刻=time.time()*1000.0
                if 现在!=观察中:
                    观察中=现在
                    待定时刻=此刻
                    有待定=True
                if 有待定 and 现在==观察中 and (此刻-待定时刻)>=自身.稳定毫秒:#安静够稳定毫秒才把这一次改动发出去
                    有待定=False
                    if 现在!=最新快照:
                        旧=最新快照
                        最新快照=现在
                        自身.发出差异(旧,现在)
        except Exception as 错误:#回调类型由注册表决定，这里收不窄
            自身.发出('error',错误)

class 技能根监视:
    '拥有有界宿主监视器，发现与读取仍走文件系统服务'
    def __init__(自身,上下文:上下文,失效:可调用,配置:监视配置):
        '注入失效回调与已解析配置'
        自身.ctx=上下文
        自身.使失效=失效
        自身.配置=配置
        自身.根={}#路径到状态
        自身.项目={}#项目根到它的技能路径
        自身.未就绪=[]#打开还没就绪的结算
        自身.拆除原因=None
        自身.拆除中=False
        自身.失效已排队=False
        自身.锁=threading.Lock()

    def 观察根(自身,根列表:list):
        '按当前发现根保留监视'
        自身.观察根体(根列表)

    def 观察根体(自身,根列表:list):
        '分类共享根与项目根并保留/释放'
        if 自身.拆除中:
            return
        #没有项目根的按共享所有权留着
        项目根表={}
        for 技能根 in 根列表:
            if 技能根.项目根 is None:
                自身.保留根(技能根,'shared:'+技能根.路径)
                continue
            项目根=技能根.项目根
            if 项目根 not in 项目根表:
                项目根表[项目根]=[]
            项目根表[项目根].append(技能根)
        #先摘再插，插入序才表示最近一次看到的项目
        for 项目根 in 项目根表:
            分组=项目根表[项目根]
            所有者='project:'+项目根
            with 自身.锁:
                if 项目根 in 自身.项目:
                    del 自身.项目[项目根]
                自身.项目[项目根]=set(技能根.路径 for 技能根 in 分组)
            for 技能根 in 分组:
                自身.保留根(技能根,所有者)
        逐出项目=False
        #超过项目上限时从最旧的开始放掉
        while True:
            with 自身.锁:
                超了=len(自身.项目)>自身.配置.项目上限
                if 超了 is False:
                    break
                try:
                    最旧=next(iter(自身.项目.items()))
                except StopIteration:#锁外可能已被掏空
                    break
                项目根,路径列表=最旧
                del 自身.项目[项目根]
            所有者='project:'+项目根
            for 路径 in 路径列表:
                自身.释放根(路径,所有者)
            逐出项目=True
        if 逐出项目:#覆盖变了，目录可能已经过期
            自身.使失效()

    def 观察宿主变更(自身,路径:str):
        '第一方写/编辑路径'
        if 自身.拆除中:
            return
        规范化=os.path.abspath(路径)
        with 自身.锁:
            状态列表=list(自身.根.values())
        for 状态 in 状态列表:
            if 是否潜在技能路径(状态.技能根,规范化):
                自身.使失效()
                return

    def 拆除(自身):
        '关闭每一个宿主监视器并收容迟到的文件系统回调'
        with 自身.锁:#先标拆除并取走未就绪结算，避免和打开方抢结算
            自身.拆除中=True
            自身.拆除原因=技能文件系统错误('skill-filesystem 监视器已拆除')
            待结算=list(自身.未就绪)
            自身.未就绪.clear()
            状态列表=list(自身.根.values())
            自身.根.clear()
            自身.项目.clear()
        for 结算 in 待结算:
            结算(False,自身.拆除原因)
        for 状态 in 状态列表:
            等待监视器打开(状态.打开中)
            监视器=状态.监视器
            状态.监视器=None
            if 监视器 is not None:
                自身.关闭监视器(监视器)

    def 保留根(自身,技能根:技能根,所有者:str):
        '增加一个所有者'
        with 自身.锁:
            状态=自身.根[技能根.路径] if 技能根.路径 in 自身.根 else None
            if 状态 is None:
                状态=根监视状态(技能根)
                自身.根[技能根.路径]=状态
            状态.所有者.add(所有者)
        if 自身.配置.是否开监视 is True:
            自身.确保监视器(状态)

    def 释放根(自身,路径:str,所有者:str):
        '去掉一个所有者'
        with 自身.锁:
            状态=自身.根[路径] if 路径 in 自身.根 else None
            if 状态 is None:
                return#并发的工作目录观察可能已经逐出同一个共享根
            状态.所有者.discard(所有者)
            仍有=len(状态.所有者)>0
            if 仍有 is False:
                del 自身.根[路径]
        if 状态 is not None and len(状态.所有者)==0:
            等待监视器打开(状态.打开中)
            监视器=状态.监视器
            状态.监视器=None
            if 监视器 is not None:
                自身.关闭监视器(监视器)

    def 确保监视器(自身,状态:根监视状态):
        '确保有健康监视'
        if 自身.拆除中 or 自身.配置.是否开监视 is False:
            return
        进行中的打开=状态.打开中
        if 进行中的打开 is not None:
            进行中的打开.事件.wait()
            错误=进行中的打开.错误
            if 错误 is not None:
                raise 错误
            return
        打开=监视打开()#一次结果，不能再往上挂链
        状态.打开中=打开
        try:
            自身.确保当前监视器(状态)
        except BaseException as 错误:
            打开.错误=错误
            打开.事件.set()
            状态.打开中=None
            raise 错误
        打开.事件.set()
        状态.打开中=None

    def 确保当前监视器(自身,状态:根监视状态):
        '核对现有句柄或替换'
        监视器=状态.监视器
        if 监视器 is not None and 状态.不健康 is False:
            当前=解析根监视模式(状态.技能根.路径,自身.配置.跟随)
            if 状态.不健康 is False and 监视器.模式 == 当前:
                return
        自身.替换监视器(状态)

    def 替换监视器(自身,状态:根监视状态):
        '替换监视句柄'
        旧句柄=状态.监视器
        状态.监视器=None
        if 旧句柄 is not None:
            自身.关闭监视器(旧句柄)
        if 自身.拆除中 or len(状态.所有者)==0:
            return
        try:
            监视器=自身.打开稳定监视器(状态)
            if 监视器 is None:
                return
            if 自身.拆除中 or len(状态.所有者)==0:
                自身.关闭监视器(监视器)
                return
            状态.监视器=监视器
            状态.不健康=False
        except BaseException as 错误:
            if 自身.拆除中 is False:#拆除中的失败不再记，发现侧会看到不完整
                状态.不健康=True
                自身.ctx.日志.警告('skill-filesystem：监视 '+状态.技能根.路径+' 失败：'+错误消息(错误))
            raise 错误

    def 打开稳定监视器(自身,状态:根监视状态)->监视句柄|None:
        '打开与现模式一致的句柄'
        while 自身.拆除中 is False and len(状态.所有者)>0:#两次探测之间模式变了就关掉重开
            模式=解析根监视模式(状态.技能根.路径,自身.配置.跟随)
            if 模式.种类=='ancestor':
                监视器=自身.打开祖先监视器(状态,模式)
            else:
                监视器=自身.打开根监视器(状态,模式)
            当前=解析根监视模式(状态.技能根.路径,自身.配置.跟随)
            if 模式 == 当前:
                return 监视器
            自身.关闭监视器(监视器)
        return None

    def 打开祖先监视器(自身,状态:根监视状态,模式:监视模式)->监视句柄:
        '监视缺失根的下一路径'
        def 监听():
            '祖先路径变化'
            自身.处理祖先监视事件(状态,模式)
        监视器=祖先路径监视器(模式.下一路径,自身.配置.探测毫秒,监听)
        def 关闭句柄():
            '摘掉该监听'
            监视器.关闭()#只摘这一路，不动别的监视
        return 监视句柄(模式,关闭句柄)

    def 处理祖先监视事件(自身,状态:根监视状态,模式:监视模式):
        '祖先路径变化'
        def 处理后台祖先事件():
            '再探模式并按需重监视'
            try:
                当前=解析根监视模式(状态.技能根.路径,自身.配置.跟随)
            except OSError as 错误:
                if 自身.拆除中 is False and len(状态.所有者)>0:
                    自身.处理监视错误(状态,错误)
                return
            if 自身.拆除中 or len(状态.所有者)==0 or 模式 == 当前:
                return
            自身.排队失效()
            状态.不健康=True
            自身.调度重监视(状态)
        工作=threading.Thread(target=处理后台祖先事件)#离开监视回调再探，避免堵住轮询线程
        工作.daemon=True
        工作.start()

    def 打开根监视器(自身,状态:根监视状态,模式:监视模式)->监视句柄:
        '目录监视已存在的根；watchUsePolling 传入根监视器以切换原生/轮询后端'
        监视器=根目录监视器(模式.锚点,自身.配置.稳定毫秒,自身.配置.探测毫秒,自身.配置.跟随,自身.配置.用轮询)
        def 关闭句柄():
            '关掉目录监视'
            监视器.关闭()
        句柄=监视句柄(模式,关闭句柄,监视器)
        已就绪=False#ready 之前的 error 算打开失败
        就绪事件=threading.Event()
        就绪错误=None
        就绪锁=threading.Lock()
        def 结算就绪(成功:bool,原因:object=None):
            'error、ready 或拆除谁先到谁结算'
            nonlocal 就绪错误
            with 就绪锁:
                if 就绪事件.is_set():
                    return
                if 成功:
                    就绪事件.set()
                    return
                if isinstance(原因,BaseException):
                    就绪错误=原因
                else:#监视器可能交出普通对象，收成异常才能往上抛
                    就绪错误=RuntimeError(str(原因))
                就绪事件.set()

        #拆除与登记同一把锁；已经拆除就不要再挂进未就绪表
        with 自身.锁:
            if 自身.拆除中:
                已拆=True
            else:
                自身.未就绪.append(结算就绪)
                已拆=False
        if 已拆:
            自身.关闭监视器(句柄)
            raise 自身.拆除原因
        def 收到错误(错误:object):
            '监视 error'
            if 已就绪 is False:
                结算就绪(False,错误)
                return
            自身.处理监视错误(状态,错误)
        def 收到就绪(*位置参数:object):
            '首次就绪'
            nonlocal 已就绪
            已就绪=True
            结算就绪(True)
        监视器.on('error',收到错误)
        监视器.on('ready',收到就绪)
        for 事件 in ('add','addDir','change','unlink','unlinkDir'):
            def 绑定(事件名:str)->可调用:
                '循环变量不能直接进闭包，这里钉住事件名'
                def 收到(路径:str):
                    '用绑定时的事件名'
                    自身.处理监视事件(状态,模式,事件名,路径)
                return 收到
            监视器.on(事件,绑定(事件))
        监视器.启动()

        #等到 ready 或失败；无论成败都从待结算表摘掉
        try:
            就绪事件.wait()
            if 就绪错误 is not None:
                raise 就绪错误
        except BaseException as 错误:
            自身.关闭监视器(句柄)
            raise 错误
        finally:
            with 自身.锁:
                if 结算就绪 in 自身.未就绪:
                    自身.未就绪.remove(结算就绪)
        return 句柄

    def 处理监视事件(自身,状态:根监视状态,模式:监视模式,事件:str,路径:str):
        '根监视事件'
        目标=os.path.abspath(路径)
        过滤根=替换(状态.技能根,路径=模式.锚点)#过滤用监视锚点，根路径和锚点在祖先模式下不是同一个
        if 自身.拆除中 or 是否相关监视事件(过滤根,事件,目标) is False:
            return
        自身.排队失效()
        if 目标==os.path.abspath(模式.锚点) and 事件=='unlinkDir':#根目录没了，要改成祖先模式
            状态.不健康=True
            自身.调度重监视(状态)

    def 处理监视错误(自身,状态:根监视状态,错误:object):
        '运行时监视错误'
        if 自身.拆除中:
            return
        自身.ctx.日志.警告('skill-filesystem：'+状态.技能根.路径+' 的监视器失败：'+错误消息(错误))
        状态.不健康=True
        自身.排队失效()
        自身.调度重监视(状态)

    def 调度重监视(自身,状态:根监视状态):
        '等当前打开结束后再确保句柄'
        当前打开=状态.打开中
        def 执行重监视():
            '收容打开失败后再确保'
            等待监视器打开(当前打开)
            try:
                自身.确保监视器(状态)
            except BaseException:
                return#这次失败已经记过，下次不完整发现会再试
            自身.排队失效()
        工作=threading.Thread(target=执行重监视)
        工作.daemon=True
        工作.start()

    def 排队失效(自身):
        '合并到下一微任务'
        if 自身.拆除中 or 自身.失效已排队:
            return
        自身.失效已排队=True
        def 微任务():
            '同一轮事件合并'
            自身.失效已排队=False
            if 自身.拆除中:
                return
            自身.使失效()
        工作=threading.Thread(target=微任务)
        工作.daemon=True
        工作.start()

    def 关闭监视器(自身,监视器:监视句柄):
        '关闭句柄并收容错误。监视器是本包句柄 dict'
        try:
            监视器.关闭()
        except BaseException as 错误:
            自身.ctx.日志.警告('skill-filesystem：关闭监视器失败：'+错误消息(错误))
