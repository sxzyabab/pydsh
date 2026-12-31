from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from collections.abc import Callable as 可调用
lazy import atexit,os,threading
lazy from ...依赖 import 虚拟终端 as 虚拟终端库
lazy from .命令活动 import 准备命令活动
lazy from .异常 import 本地子进程错误
lazy from .终端 import 本地终端句柄,贯通流
lazy from ..子进程 import 子进程运行时
lazy from ..子进程 import 可执行未找到错误
lazy from .启动 import 启动子进程,子环境工具,输出收集器,受管进程绑定工具,受管句柄工具
lazy from .进程检查 import 节点平台工具
lazy from .Linux范围选择 import Linux范围选择器
lazy from .Windows作业 import 探测Windows作业,启动Windows作业
lazy from .Windows进程检查 import Windows进程检查器
lazy from .Linux范围 import 启动Linux范围
lazy from ..子进程.类型 import 进程环境,终端环境,启动规格,终端启动规格
lazy from .Linux范围 import (
    探测Linux管理器,
    探测Linux原生,
    准备Linux终端范围,
    直接范围,
)
lazy from .进程检查 import (
    进程身份,
    创建进程检查器,
    Posix进程检查器,
    Linux进程检查器,
    Mac进程检查器,
    组内有活成员,
)
lazy from . import (
    异常,
    启动,
    Linux范围,
    Linux范围选择,
    Windows作业,
    Windows进程检查,
    进程检查,
    终端,
    命令活动,
    控制派生,
    输出,
    运行器启动,
    运行器协议,
    引导入口,
)
if os.name!='nt':#登录解释器数据库只有 POSIX 有
    import pwd as 口令库
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=(
    '本地子进程运行时','本地子进程错误',
    '启动子进程','子环境工具','输出收集器','受管进程绑定工具',
    '进程身份','创建进程检查器','Posix进程检查器','Linux进程检查器','Mac进程检查器','组内有活成员',
    '本地终端句柄','贯通流',
)

class 环境键值工具:
    '按平台大小写语义读取环境键'

    @staticmethod
    def 环境键值(环境:进程环境|None,键名:str)->object|None:
        '用平台大小写不敏感语义读取一个 Windows 环境键'
        if 环境 is None:
            return None
        表=环境.转字典()
        if 键名 in 表:
            return 表[键名]
        if os.name!='nt':#非 Windows 环境名区分大小写
            return None
        规范=键名.upper()
        for 环境键,环境值 in 表.items():
            if str(环境键).upper()==规范:
                return 环境值
        return None

def 目标环境(规格:启动规格|终端启动规格)->进程环境:
    '空字节校验后叠控制通道标记'
    参数表=list(规格.参数)
    for 下标,参数值 in enumerate(参数表):
        if '\0' in str(参数值):
            属性名='file' if 下标==0 else 'args['+str(下标-1)+']'
            raise TypeError("参数 '"+属性名+"' 必须是不含空字节的字符串。收到 "+repr(参数值))
    工作目录=规格.工作目录
    if 工作目录 is not None and '\0' in str(工作目录):
        raise TypeError("属性 'options.cwd' 必须是不含空字节的字符串。收到 "+repr(工作目录))
    环境=子环境工具.子环境(规格.环境)
    for 环境键,环境值 in 环境.项:
        if '\0' in str(环境键) or (环境值 is not None and '\0' in str(环境值)):
            raise TypeError("属性 'options.env["+repr(环境键)+"]' 必须是不含空字节的字符串。")
    return 控制派生.控制派生工具.控制环境(环境,None)

class 本地子进程运行时(子进程运行时):
    '拆除与宿主退出都只等进程自己结束'
    def __init__(自身,上下文:上下文):
        '登记为子进程服务，并挂拆除与宿主退出收尾'
        super().__init__(上下文)
        自身.存活=set()
        自身.终端表=set()
        自身.控制通道=set()
        自身.内部={}#spawn 测试钩子
        自身.回退警告已发=False
        自身.Linux深探测已过=False
        def 探测范围()->bool:
            '当前内部覆盖下 Linux 原生是否可用'
            return 探测Linux原生(自身.内部)
        def 确认管理器()->bool:
            '当前内部覆盖下用户管理器是否仍可达'
            return 探测Linux管理器(自身.内部)
        自身.Linux范围选择=Linux范围选择器(探测范围,确认管理器)
        自身.终端检查器=None
        def 登记拆除()->可调用:
            'Cordis 在加载时调用本函数，拆纤程时调用返回的拆除器'
            def 宿主退出时():
                '解释器退出时等到受管进程自己结束'
                自身.为宿主退出终止()
            atexit.register(宿主退出时)
            def 停掉():
                '阻塞到受管进程与终端自己退出，再摘掉退出收尾'
                try:
                    自身.销毁受管进程()
                finally:#atexit 可能已经跑过
                    try:
                        atexit.unregister(宿主退出时)
                    except ValueError:
                        pass
            return 停掉
        上下文.副作用(登记拆除,'local subprocess teardown')

    def 为宿主退出终止(自身):
        '遍历存活集合，分别等待每个目标自己退出'
        for 句柄 in list(自身.存活):
            try:
                句柄.为宿主退出终止()
            except (本地子进程错误,OSError):#一个目标失败不得挡住其余
                pass
        for 终端 in list(自身.终端表):
            try:
                终端.为宿主退出终止()
            except (本地子进程错误,OSError):
                pass

    def 销毁受管进程(自身):
        '阻塞到进程树和终端自己退出。不向还在跑的进程发信号'
        失败列表=[]
        for 句柄 in list(自身.存活):
            try:
                句柄.完成.wait()
            except Exception as 错误:
                失败列表.append(错误)
            try:
                句柄.等待退出()
            except Exception as 错误:
                失败列表.append(错误)
            自身.存活.discard(句柄)
        for 终端 in list(自身.终端表):
            try:
                终端.完成.wait()
            except Exception as 错误:
                失败列表.append(错误)
            自身.终端表.discard(终端)
        for 控制 in list(自身.控制通道):
            try:
                控制.close()
            except OSError:
                pass
        自身.控制通道.clear()
        if len(失败列表)==1:
            raise 失败列表[0]
        if len(失败列表)>1:
            raise 本地子进程错误('本地子进程拆除失败：'+'；'.join(str(失败项) for 失败项 in 失败列表))

    def 解析可执行文件(自身,命令:str,环境:进程环境|None=None,信号:object=None)->str:
        '绝对路径核验；裸名按擦洗后 PATH 查找；带分隔符的相对路径拒绝'
        if 命令 is None or len(str(命令))==0:
            raise 本地子进程错误('subprocess-local：可执行文件不能为空')
        查找环境=子环境工具.子环境(环境)
        绝对=os.path.isabs(命令)
        if (not 绝对) and (('/' in 命令) or (os.name=='nt' and '\\' in 命令)):
            raise 本地子进程错误('subprocess-local：命令 '+repr(命令)+' 是相对路径；请使用绝对路径或 PATH 上的裸名称')
        if 绝对:
            候选列表=[命令]
        else:
            候选列表=自身.可执行候选(命令,查找环境)
        for 候选 in 候选列表:
            try:
                if not os.path.isfile(候选):
                    continue
                if not os.access(候选,os.X_OK):
                    continue
                return 候选
            except OSError:
                continue
        if 绝对:
            raise 可执行未找到错误('subprocess-local：命令 '+repr(命令)+' 不是可执行文件')
        raise 可执行未找到错误('subprocess-local：在 PATH 上找不到命令 '+repr(命令))

    def 可执行候选(自身,命令:str,环境:进程环境)->list:
        '每个 PATH 目录相对 cwd 拼出绝对候选'
        路径=环境键值工具.环境键值(环境,'PATH')
        if 路径 is None:
            路径=''
        if os.name=='nt' and os.path.splitext(命令)[1]=='':
            扩展串=环境键值工具.环境键值(环境,'PATHEXT')
            if 扩展串 is None:#Windows 缺省 PATHEXT
                扩展串='.COM;.EXE;.BAT;.CMD'
            扩展列表=扩展串.split(';')
        else:
            扩展列表=['']
        分隔=os.pathsep
        候选列表=[]
        for 目录 in 路径.split(分隔):
            for 扩展 in 扩展列表:
                候选列表.append(os.path.abspath(os.path.join(os.getcwd(),目录,命令+扩展)))
        return 候选列表

    def 选择包含模式(自身,种类:str)->str:
        'Linux 可用时走 scope。其余平台回退，并警告包含变弱'
        平台=自身.内部['platform'] if 'platform' in 自身.内部 and 自身.内部['platform'] is not None else 节点平台工具.节点平台()
        回退原因=None
        if 平台=='linux':
            决定=自身.Linux范围选择.选择()
            if 决定.种类=='scope':
                自身.Linux深探测已过=True
                return 'linux-scope'
            回退原因='当前用户的 systemd scope 或私有引导不可用'
        if 平台=='win32' and 种类=='ordinary' and 探测Windows作业(自身.内部):
            return 'windows-job'
        自身.警告回退(平台,种类,回退原因)
        return 'fallback'

    def 警告回退(自身,平台:str,种类:str,选定原因:str|None=None):
        '提供方生命周期内只警告一次'
        if 自身.回退警告已发:
            return
        自身.回退警告已发=True
        if 选定原因 is not None:
            原因=选定原因
        elif 平台=='darwin':
            原因='macOS 没有可持久拥有进程范围的机制'
        elif 平台=='win32':
            if 种类=='terminal':
                原因='Windows 终端会话不进 Job'
            else:
                原因='Windows 上普通进程只保证直接子进程和父子树'
        else:
            原因='平台 '+str(平台)+' 没有原生受管范围'
        文案='本地子进程使用较弱的进程树包含，因为'+原因+'。逃出进程组或直接父子树的后代，不保证能被观察到，也不保证能拖住等待退出'
        自身.所属上下文.日志.警告(文案)

    def 终端环境(自身,信号:object=None)->终端环境:
        '查看本机执行环境里的壳选择事实'
        if os.name=='nt':
            平台='windows'
            壳=os.environ['ComSpec'] if 'ComSpec' in os.environ else None
        else:
            平台='posix'
            if 'SHELL' in os.environ:
                壳=os.environ['SHELL']
            else:#登录数据库里的解释器
                壳=口令库.getpwuid(os.getuid()).pw_shell
        默认=壳 if 壳 is not None and len(壳)>0 else None
        return 终端环境(平台,默认)

    def 启动(自身,规格:启动规格)->object:
        '按规格 spawn，纳入存活集合；整树退出后释放所有权。规格是启动规格'
        包含模式=自身.选择包含模式('ordinary')
        if 包含模式=='linux-scope':
            启动结果=启动Linux范围(规格,子环境工具.子环境(规格.环境),自身.内部)
            句柄=受管句柄工具.绑定受管进程(规格,启动结果,自身.内部)
        elif 包含模式=='windows-job':
            启动结果=启动Windows作业(规格,子环境工具.子环境(规格.环境),自身.内部)
            句柄=受管句柄工具.绑定受管进程(规格,启动结果,自身.内部)
        else:
            句柄=启动子进程(规格,自身.内部)
        自身.存活.add(句柄)
        控制=句柄.控制
        if 控制 is not None:
            自身.控制通道.add(控制)
            def 控制关闭(*位置参数:object):
                '控制端关闭后从集合移除'
                自身.控制通道.discard(控制)
            if hasattr(控制,'once'):
                控制.once('close',控制关闭)
            elif hasattr(控制,'监听'):#中文贯通
                控制.一次('close',控制关闭)
        def 释放():
            '孩子结局落定后等整树，再释放所有权'
            句柄.完成.wait()
            try:
                句柄.等待退出()
            finally:#等待失败也释放所有权
                自身.存活.discard(句柄)
        threading.Thread(target=释放,daemon=True).start()#不占启动调用
        return 句柄

    def 启动终端(自身,规格:终端启动规格)->本地终端句柄:
        'POSIX 用标准库 pty、Windows 用 pywinpty 分配伪终端。Linux 可用时走 scope'
        #校验程序，并准备检查器、包含模式与环境
        参数表=list(规格.参数)
        if len(参数表)==0 or 参数表[0] is None or len(str(参数表[0]))==0:
            raise 本地子进程错误('subprocess-local：终端 argv 必须包含一个程序')
        平台=自身.内部['platform'] if 'platform' in 自身.内部 and 自身.内部['platform'] is not None else 节点平台工具.节点平台()
        if 自身.终端检查器 is not None:
            检查器=自身.终端检查器
        elif 平台=='win32':
            检查器=Windows进程检查器()
        else:
            检查器=创建进程检查器()
        包含模式=自身.选择包含模式('terminal')
        环境=目标环境(规格)
        活动=准备命令活动(规格,环境,平台)
        启动参数表=参数表 if 活动 is None else list(活动.参数表)
        启动环境=活动.环境 if 活动 is not None else 环境
        类型=规格.终端类型#经 TERM 交给子进程
        行数=规格.行数
        列数=规格.列数
        工作目录=规格.工作目录
        环境项=list(启动环境.项)
        环境项.append(('TERM',类型))
        环境=进程环境(tuple(环境项))
        范围=None
        #scope 经 systemd-run；失败时清掉范围和 shell 活动
        try:
            if 包含模式=='linux-scope':
                范围项=list(启动环境.项)
                if 规格.工作目录!='':
                    范围项.append(('PWD',规格.工作目录))
                范围项.append(('TERM',类型))
                范围环境=进程环境(tuple(范围项))
                范围规格=终端启动规格(tuple(启动参数表),规格.工作目录,规格.行数,规格.列数,规格.终端类型,规格.宽限毫秒,范围环境,规格.观测命令活动)
                范围=准备Linux终端范围(范围规格,范围环境,自身.内部)
                工作目录=范围.cwd
                环境=范围.env
                终端=虚拟终端库.启动(范围.command,list(范围.args),环境=环境.转字典() if type(环境) is 进程环境 else 环境,工作目录=工作目录,行数=行数,列数=列数)
            else:
                终端=虚拟终端库.启动(启动参数表[0],启动参数表[1:],环境=环境.转字典(),工作目录=工作目录,行数=行数,列数=列数)
        except Exception:
            if 范围 is not None:
                范围.清理()
            if 活动 is not None:
                活动.拆除()
            raise
        #句柄还没构造完时，所有者探活也要当它在跑
        构造中的句柄=None
        所有者=None
        结算结局=None
        if 范围 is not None:
            def 是否在跑()->bool:
                '句柄未发布前当仍运行'
                return True if 构造中的句柄 is None else 构造中的句柄.运行中
            所有者=范围.绑定所有者(直接范围(是否在跑))#不向直接进程发信号
            结算结局=范围.结算结局
        def 静止摘表():
            '从存活集合移除'
            自身.终端表.discard(构造中的句柄)
        构造中的句柄=本地终端句柄(
            终端,检查器,规格.宽限毫秒,平台,所有者,结算结局,活动,静止摘表,规格.观测命令活动 is True,
        )
        句柄=构造中的句柄
        自身.终端表.add(句柄)
        def 释放():
            '终端退出后拆除会话。shell 活动由客户端回收'
            if 规格.观测命令活动 is True:
                return
            句柄.终止()#阻塞到会话自己退出，失败则抛出
            自身.终端表.discard(句柄)
        def 等结局():
            '等顶层退出写下后再释放所有权'
            句柄.完成.wait()
            释放()
        threading.Thread(target=等结局,daemon=True).start()
        return 句柄

default=本地子进程运行时#框架槽
