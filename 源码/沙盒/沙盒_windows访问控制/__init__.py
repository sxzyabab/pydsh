'DeepSeek Harness 沙箱 seam 的 Windows ACL 写入限制沙箱后端'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类
lazy import os,ctypes

lazy from .acl import ACL工具
lazy from .异常 import Win32错误,访问控制错误
lazy from .ffi import Win32指针工具,启动信息输入
lazy from .路径边界 import 路径边界工具
lazy from .spawn import 管道工具,进程等待工具,进程启动,命令行工具,管道子进程,继承子进程
lazy from .令牌 import 已知身份
lazy from . import win32_abi as abi
lazy from .工作区sid import 写入SID工具
lazy from .授权 import ACL写入授权,聚合错误
lazy from . import acl,异常,ffi,路径边界,spawn,令牌,win32_abi,工作区sid,授权
if 仅类型检查:
    from .ffi import Win32绑定表

@数据类(frozen=True)
class 子进程结果:
    '隔离子进程结算后的标准输出、标准错误和退出码'
    标准输出:bytes
    标准错误:bytes
    退出码:int

@数据类
class 已生成进程:
    '已经在受限令牌下创建、尚未等待的子进程'
    进程号:int
    等待:object

class SID释放工具:
    '释放可选 SID 并把失败记进列表'

    @staticmethod
    def 尽力释放SID(接口:Win32绑定表,sid指针:object,标签:str,失败列表:list):
        '释放一个可选 SID。失败记进列表，不打断兄弟清理'
        if sid指针 is None:
            return
        try:
            释放=接口.localFree(sid指针)
            if not Win32指针工具.是否空指针(释放):
                Win32指针工具.抛上次错误(接口,'LocalFree',标签)
        except BaseException as 错误:
            失败列表.append(错误)

@数据类
class 访问控制选项:
    '打开 ACL 沙箱时的模式、可写目录和临时目录。带临时目录区分没给和显式空'
    模式:str
    可写目录:list
    带临时目录:bool
    临时目录:object=None
    管理访问控制:bool=True
    写入身份:object=None
    临时写入身份:object=None

@数据类
class 生成规格:
    '一次受限 spawn。没给标准流时走管道，没给工作目录时用进程当前目录'
    命令:str
    参数:list
    标准流:object=None
    带标准流:bool=False
    工作目录:object=None
    带工作目录:bool=False
    控制描述符:object=None
    带控制描述符:bool=False

class ACL沙箱:
    'init 失败即关。dispose 只撤临时授权，工作区 ACE 留下'
    def __init__(自身,选项:访问控制选项):
        '按模式收下可写目录、临时目录和写入 SID'
        #可写目录必须已经存在。带临时目录区分没给和显式空
        自身.mode=选项.模式
        自身._manageDacls=选项.管理访问控制
        自身.writableDirs=[]
        for 目录 in 选项.可写目录:
            绝对=os.path.abspath(目录)
            if not os.path.exists(绝对) or not os.path.isdir(绝对):
                raise 访问控制错误('AclSandbox 的可写目录不存在或不是目录')
            自身.writableDirs.append(绝对)
        自身._tempDirDefined=选项.带临时目录
        自身._tempDirOption=选项.临时目录 if 选项.带临时目录 else None
        自身.writeSid=选项.写入身份
        自身.tempWriteSid=选项.临时写入身份
        #workspace-write 必须有 SID；只读不能带临时目录或 SID
        if 自身.mode=='workspace-write' and 自身.writeSid is None:
            raise 访问控制错误('AclSandbox 的 workspace-write 需要一个写入 SID — 通过 workspaceWriteSid() 从工作区推导')
        if 自身.mode=='workspace-write' and not 自身._tempDirDefined:
            raise 访问控制错误('AclSandbox 的 workspace-write 需要显式的私有临时目录或 null')
        if 自身.mode=='read-only' and 自身._tempDirDefined and 自身._tempDirOption is not None:
            raise 访问控制错误('AclSandbox 的只读模式不接受临时目录')
        if 自身.mode=='read-only' and (自身.writeSid is not None or 自身.tempWriteSid is not None):
            raise 访问控制错误('AclSandbox 的只读模式不接受写入 SID')
        if 自身.mode=='workspace-write' and 自身._tempDirOption is not None and 自身.tempWriteSid is None:
            raise 访问控制错误('AclSandbox 的 workspace-write 带临时目录时需要一个临时写入 SID — 通过 tempWriteSid() 推导')
        if 自身._tempDirDefined and 自身._tempDirOption is None and 自身.tempWriteSid is not None:
            raise 访问控制错误('AclSandbox 的临时写入 SID 需要临时目录')
        if 自身.writeSid is not None and 自身.tempWriteSid==自身.writeSid:
            raise 访问控制错误('AclSandbox 的工作区写入 SID 与临时写入 SID 必须不同')
        #槽位等初始化再填
        自身._tempDirResolved=None
        自身._tempDirUnset=True
        自身._api=None
        自身._token=None
        自身._writeSidPtr=None
        自身._tempWriteSidPtr=None
        自身._sidAllocations=[]
        自身._grantedPaths=[]

    @property
    def tempDir(自身)->str|None:
        '已解析临时目录。init 之前，或关掉临时授予时，为 null'
        if 自身._tempDirUnset:
            return None#与 TS undefined 等价
        return 自身._tempDirResolved

    def 初始化(自身):
        '创建受限令牌并应用能力 SID。每个实例只能做一次'
        if 自身._api is not None:
            raise 访问控制错误('AclSandbox 已经初始化过了')
        接口=Win32指针工具.解析绑定()
        进程句柄=接口.openProcess(abi.进程查询信息,0,os.getpid())
        if Win32指针工具.是否空指针(进程句柄):
            Win32指针工具.抛上次错误(接口,'OpenProcess','pid '+str(os.getpid()))
        令牌槽=Win32指针工具.分配指针槽()
        打开码=接口.openProcessToken(进程句柄,abi.令牌查询|abi.令牌复制|abi.令牌调整默认|abi.令牌指派主,令牌槽)
        if 打开码==0:
            win32码=接口.getLastError()#先记下码，随后的关闭会盖掉它
            接口.closeHandle(进程句柄)
            Win32指针工具.抛Win32(接口,'OpenProcessToken',win32码,'pid '+str(os.getpid()))
        if 接口.closeHandle(进程句柄)==0:
            Win32指针工具.抛上次错误(接口,'CloseHandle','OpenProcess process handle')
        当前令牌=Win32指针工具.解码指针(令牌槽)
        if 当前令牌 is None:
            Win32指针工具.抛Win32(接口,'OpenProcessToken',接口.getLastError(),'空令牌句柄')
        当前令牌打开=True
        受限令牌=None
        try:
            def 解析SID(sid:str)->object:
                sid槽=Win32指针工具.分配指针槽()
                if 接口.convertStringSidToSidW(sid,sid槽)==0:
                    Win32指针工具.抛上次错误(接口,'ConvertStringSidToSidW',sid)
                解析出的指针=Win32指针工具.解码指针(sid槽)
                if 解析出的指针 is None:
                    raise Win32错误('ConvertStringSidToSidW',接口.getLastError(),sid)
                return 解析出的指针
            #解析 SID，并拒绝和可写目录重叠的临时目录
            自身._writeSidPtr=None if 自身.writeSid is None else 解析SID(自身.writeSid)
            自身._tempWriteSidPtr=None if 自身.tempWriteSid is None else 解析SID(自身.tempWriteSid)
            if 自身.mode=='read-only' or 自身._tempDirOption is None:
                临时目录=None
            else:
                临时目录=自身._tempDirOption
            if 临时目录 is not None:
                if not os.path.exists(临时目录) or not os.path.isdir(临时目录):
                    raise 访问控制错误('AclSandbox 的临时目录不存在或不是目录')
                for 可写目录 in 自身.writableDirs:
                    if 路径边界工具.包含目录(可写目录,临时目录) or 路径边界工具.包含目录(临时目录,可写目录):
                        raise 访问控制错误('AclSandbox 的私有临时目录必须与可写目录不相交')
            自身._tempDirResolved=临时目录
            自身._tempDirUnset=False
            #自己管 DACL 时才授予；临时 ACE 记下来，失败才能撤
            if 自身._manageDacls:
                if 自身._writeSidPtr is not None:
                    for 路径 in 自身.writableDirs:
                        ACL工具.授予写入(接口,路径,自身._writeSidPtr)
                    if 临时目录 is not None and 自身._tempWriteSidPtr is not None:
                        自身._grantedPaths.append((临时目录,自身._tempWriteSidPtr))
                        ACL工具.授予写入(接口,临时目录,自身._tempWriteSidPtr)
            #造受限令牌，再把默认 DACL 收成能力 SID
            所需槽=Win32指针工具.分配无符号32()
            接口.getTokenInformation(当前令牌,abi.令牌组信息,None,0,所需槽)#预期 ERROR_INSUFFICIENT_BUFFER
            所需=Win32指针工具.解码无符号32(所需槽)
            if 所需==0:
                Win32指针工具.抛上次错误(接口,'GetTokenInformation','TokenGroups size query')
            if 所需<abi.令牌组偏移:
                Win32指针工具.抛Win32(接口,'GetTokenInformation',接口.getLastError(),'implausible TokenGroups size '+str(所需))
            组字节=bytearray(所需)
            组缓冲=(ctypes.c_ubyte*所需).from_buffer(组字节)
            if 接口.getTokenInformation(当前令牌,abi.令牌组信息,组缓冲,所需,所需槽)==0:
                Win32指针工具.抛上次错误(接口,'GetTokenInformation','TokenGroups')
            组数=int.from_bytes(组字节[0:4],'little')
            登录SID=None
            for 下标 in range(组数):
                基=abi.令牌组偏移+下标*abi.SID与属性大小
                sid指针=Win32指针工具.解码缓冲内指针(组字节,基)
                属性=int.from_bytes(组字节[基+8:基+12],'little')
                是登录=((属性&abi.组登录标识)&0xFFFFFFFF)==(abi.组登录标识&0xFFFFFFFF)
                if sid指针 is None or not 是登录:
                    continue
                sid长度=接口.getLengthSid(sid指针)
                if sid长度==0:
                    Win32指针工具.抛上次错误(接口,'GetLengthSid','logon SID group '+str(下标))
                副本=接口.localAlloc(0x40,sid长度)#LMEM_ZEROINIT，供后续 LocalFree
                if Win32指针工具.是否空指针(副本):
                    Win32指针工具.抛上次错误(接口,'LocalAlloc','logon SID group '+str(下标))
                if 接口.copySid(sid长度,副本,sid指针)==0:
                    接口.localFree(副本)
                    Win32指针工具.抛上次错误(接口,'CopySid','logon SID group '+str(下标))
                登录SID=副本
                break
            if 登录SID is None:
                raise 访问控制错误(f'CreateRestrictedToken 的前置条件失败：在 {组数} 个令牌组里没找到登录 SID')
            自身._sidAllocations.append(登录SID)
            世界SID=接口.localAlloc(0x40,abi.安全最大SID大小)#LMEM_ZEROINIT，供后续 LocalFree
            if Win32指针工具.是否空指针(世界SID):
                Win32指针工具.抛上次错误(接口,'LocalAlloc','CreateWellKnownSid type '+str(abi.世界SID类型))
            大小槽=Win32指针工具.分配无符号32()
            Win32指针工具.编码无符号32(大小槽,abi.安全最大SID大小)
            if 接口.createWellKnownSid(abi.世界SID类型,None,世界SID,大小槽)==0:
                接口.localFree(世界SID)
                Win32指针工具.抛上次错误(接口,'CreateWellKnownSid','type '+str(abi.世界SID类型))
            if 接口.isValidSid(世界SID)==0:
                接口.localFree(世界SID)
                Win32指针工具.抛上次错误(接口,'IsValidSid','CreateWellKnownSid type '+str(abi.世界SID类型))
            自身._sidAllocations.append(世界SID)
            写入SID指针列表=[指针项 for 指针项 in [自身._writeSidPtr,自身._tempWriteSidPtr] if 指针项 is not None]
            已知=已知身份(世界SID)
            if 自身.mode=='read-only':
                限制列表=[登录SID,已知.世界]
            elif len(写入SID指针列表)==0:
                raise 访问控制错误('createRestrictedToken: workspace-write 的限制列表至少需要一个写入 SID')
            else:
                限制列表=[登录SID,已知.世界,*写入SID指针列表]
            限制缓冲=bytearray(abi.SID与属性大小*len(限制列表))
            for 下标,条目SID in enumerate(限制列表):
                偏移=abi.SID与属性大小*下标
                限制缓冲[偏移:偏移+8]=Win32指针工具.指针地址(条目SID).to_bytes(8,'little')
            限制视图=(ctypes.c_ubyte*len(限制缓冲)).from_buffer(限制缓冲)
            令牌槽=Win32指针工具.分配指针槽()
            创建码=接口.createRestrictedToken(当前令牌,abi.禁用最大特权|abi.受限用户令牌|abi.写入受限,0,None,0,None,len(限制列表),限制视图,令牌槽)
            if 创建码==0:
                Win32指针工具.抛上次错误(接口,'CreateRestrictedToken','restricting SIDs: '+str(len(限制列表)))
            受限令牌=Win32指针工具.解码指针(令牌槽)
            if 受限令牌 is None:
                Win32指针工具.抛Win32(接口,'CreateRestrictedToken',接口.getLastError(),'空令牌句柄')
            自身._token=受限令牌
            默认SID=自身._tempWriteSidPtr if 自身._tempWriteSidPtr is not None else (自身._writeSidPtr if 自身._writeSidPtr is not None else 世界SID)
            所需槽=Win32指针工具.分配无符号32()
            接口.getTokenInformation(受限令牌,abi.令牌默认DACL,None,0,所需槽)#预期 ERROR_INSUFFICIENT_BUFFER
            所需=Win32指针工具.解码无符号32(所需槽)
            if 所需==0:
                Win32指针工具.抛上次错误(接口,'GetTokenInformation','TokenDefaultDacl size query')
            缓冲=bytearray(所需)
            缓冲视图=(ctypes.c_ubyte*所需).from_buffer(缓冲)
            if 接口.getTokenInformation(受限令牌,abi.令牌默认DACL,缓冲视图,所需,所需槽)==0:
                Win32指针工具.抛上次错误(接口,'GetTokenInformation','TokenDefaultDacl')
            当前DACL=Win32指针工具.解码缓冲内指针(缓冲,0)
            if 当前DACL is None:
                raise 访问控制错误('setTokenDefaultDaclGrant: 令牌没有可供扩展的默认 DACL')
            新DACL槽=Win32指针工具.分配指针槽()
            结果=接口.setEntriesInAclW(1,ACL工具.构建显式访问(默认SID,abi.授予访问,abi.文件全访问),当前DACL,新DACL槽)
            if 结果!=abi.错误成功:
                Win32指针工具.抛Win32(接口,'SetEntriesInAclW',结果,'default DACL merge')
            新DACL=Win32指针工具.解码指针(新DACL槽)
            if 新DACL is None:
                Win32指针工具.抛Win32(接口,'SetEntriesInAclW',结果,'合并后的默认 DACL 为空')
            信息=bytearray(8)
            信息[0:8]=Win32指针工具.指针地址(新DACL).to_bytes(8,'little')
            信息视图=(ctypes.c_ubyte*8).from_buffer(信息)
            if 接口.setTokenInformation(受限令牌,abi.令牌默认DACL,信息视图,8)==0:
                win32码=接口.getLastError()
                接口.localFree(新DACL)
                Win32指针工具.抛Win32(接口,'SetTokenInformation',win32码,'TokenDefaultDacl')
            接口.localFree(新DACL)
            if 接口.closeHandle(当前令牌)==0:
                Win32指针工具.抛上次错误(接口,'CloseHandle','当前进程令牌')
            当前令牌打开=False
            自身._api=接口
        except BaseException as 错误:
            #失败即关：关令牌、撤临时 ACE、释放 SID；清理再失败则聚合
            清理失败=[]
            if 当前令牌打开 and 接口.closeHandle(当前令牌)==0:
                清理失败.append(Win32错误('CloseHandle',接口.getLastError(),'初始化失败后的当前进程令牌'))
            if 受限令牌 is not None and 接口.closeHandle(受限令牌)==0:
                清理失败.append(Win32错误('CloseHandle',接口.getLastError(),'初始化失败后的受限令牌'))
            for 路径,sid指针 in 自身._grantedPaths:
                try:
                    ACL工具.撤销写入(接口,路径,sid指针)
                except BaseException as 清理错误:
                    清理失败.append(清理错误)
            for 标签,sid指针 in (('工作区写入 SID',自身._writeSidPtr),('临时写入 SID',自身._tempWriteSidPtr)):
                SID释放工具.尽力释放SID(接口,sid指针,标签,清理失败)
            for sid指针 in 自身._sidAllocations[:]:
                自身._sidAllocations.remove(sid指针)
                SID释放工具.尽力释放SID(接口,sid指针,'初始化时的 SID 分配',清理失败)
            自身._token=None
            自身._writeSidPtr=None
            自身._tempWriteSidPtr=None
            自身._tempDirResolved=None
            自身._tempDirUnset=True
            自身._grantedPaths=[]
            if len(清理失败)>0:
                raise 聚合错误([错误,*清理失败],'AclSandbox 初始化失败，且另有 '+str(len(清理失败))+' 项清理也失败')
            raise 错误

    def 生成(自身,选项:生成规格)->已生成进程:
        '在受限令牌下 spawn。失败即关闭'
        接口=自身._api
        令牌=自身._token
        if 接口 is None or 令牌 is None:
            raise 访问控制错误('AclSandbox 尚未初始化：请先调用 init()')
        if 选项.带控制描述符 and 选项.控制描述符 is not None and not (选项.带标准流 and 选项.标准流=='inherit'):
            raise 访问控制错误('控制管道需要继承的 stdio')
        参数=选项.参数
        if 选项.带工作目录 and 选项.工作目录 is not None and 选项.工作目录!='':
            工作目录=选项.工作目录
        else:
            工作目录=os.getcwd()#缺省或空串则用进程 cwd，对齐 ||
        启动=进程启动(选项.命令,参数,工作目录)
        if 选项.带标准流 and 选项.标准流=='inherit':
            #控制描述符只参与上面的拒绝，spawn 不读它
            作业=接口.createJobObjectW(None,None)
            if Win32指针工具.是否空指针(作业):
                Win32指针工具.抛上次错误(接口,'CreateJobObjectW')
            信息=bytearray(abi.作业扩展限制大小)
            信息[abi.作业扩展限制旗标偏移:abi.作业扩展限制旗标偏移+4]=abi.关闭即杀作业.to_bytes(4,'little')#写入 LimitFlags
            信息视图=(ctypes.c_ubyte*len(信息)).from_buffer(信息)
            if 接口.setInformationJobObject(作业,abi.作业扩展限制类,信息视图,len(信息))==0:
                win32码=接口.getLastError()#先记下码，关句柄会盖掉它
                接口.closeHandle(作业)
                Win32指针工具.抛Win32(接口,'SetInformationJobObject',win32码)
            标准入=接口.getStdHandle(abi.标准输入句柄)
            标准出句柄=接口.getStdHandle(abi.标准输出句柄)
            标准误句柄=接口.getStdHandle(abi.标准错误句柄)
            if Win32指针工具.是否空指针(标准入) or Win32指针工具.是否空指针(标准出句柄) or Win32指针工具.是否空指针(标准误句柄):
                接口.closeHandle(作业)
                Win32指针工具.抛上次错误(接口,'GetStdHandle','空的标准句柄')
            def 使可继承(句柄:object,标签:str):
                if 接口.setHandleInformation(句柄,abi.句柄可继承,abi.句柄可继承)==0:
                    Win32指针工具.抛上次错误(接口,'SetHandleInformation',标签+'（启用继承）')
            def 恢复继承(句柄:object):
                接口.setHandleInformation(句柄,abi.句柄可继承,0)#清继承位，失败故意不检查
            使可继承(标准入,'stdin')
            使可继承(标准出句柄,'stdout')
            使可继承(标准误句柄,'stderr')
            启动信息=Win32指针工具.分配启动信息()
            Win32指针工具.编码启动信息(启动信息,启动信息输入(abi.启动信息W大小,abi.使用标准句柄,标准入,标准出句柄,标准误句柄))
            进程信息=Win32指针工具.分配进程信息()
            命令行=命令行工具.构建命令行(启动.命令,启动.参数)
            创建码=接口.createProcessAsUserW(令牌,None,命令行,None,None,1,abi.挂起创建,None,启动.工作目录,启动信息,进程信息)
            #无论创建成败，都把继承位恢复回去
            恢复继承(标准入)
            恢复继承(标准出句柄)
            恢复继承(标准误句柄)
            if 创建码==0:
                win32码=接口.getLastError()
                接口.closeHandle(作业)
                Win32指针工具.抛Win32(接口,'CreateProcessAsUserW',win32码)
            进程信息输出=Win32指针工具.解码进程信息(进程信息)
            进程句柄=进程信息输出.hProcess
            线程句柄=进程信息输出.hThread
            if 进程句柄 is None or 线程句柄 is None:
                接口.closeHandle(作业)
                raise 访问控制错误(f'CreateProcessAsUserW 返回成功，但进程/线程句柄为空（pid {进程信息输出.dwProcessId}）')
            #先放进关闭即杀作业，再恢复被挂起的主线程
            if 接口.assignProcessToJobObject(作业,进程句柄)==0:
                win32码=接口.getLastError()
                接口.terminateProcess(进程句柄,1)
                接口.closeHandle(线程句柄)
                接口.closeHandle(进程句柄)
                接口.closeHandle(作业)
                Win32指针工具.抛Win32(接口,'AssignProcessToJobObject',win32码,'pid '+str(进程信息输出.dwProcessId))
            if 接口.resumeThread(线程句柄)==0xFFFFFFFF:
                win32码=接口.getLastError()
                接口.closeHandle(线程句柄)
                接口.closeHandle(进程句柄)
                接口.closeHandle(作业)#关掉作业会杀掉还挂着的进程
                Win32指针工具.抛Win32(接口,'ResumeThread',win32码,'pid '+str(进程信息输出.dwProcessId))
            接口.closeHandle(线程句柄)
            原生=继承子进程(进程信息输出.dwProcessId,进程句柄,作业)
            退出码=None
            def 等待()->子进程结果:
                nonlocal 退出码
                if 退出码 is None:#第一次等待才读退出码
                    退出码=进程等待工具.等待退出(接口,原生.进程)
                if 接口.closeHandle(原生.作业)==0:
                    Win32指针工具.抛上次错误(接口,'CloseHandle','关闭即终止的作业')
                return 子进程结果(b'',b'',退出码)#继承时两路标准流是空的
            return 已生成进程(原生.进程号,等待)
        #管道模式先排空两路，退出码仍等第一次等待
        标准入=管道工具.创建管道(接口)
        标准出管道=管道工具.创建管道(接口)
        标准误管道=管道工具.创建管道(接口)
        管道工具.设可继承(接口,标准入.读端,'标准输入读端')
        管道工具.设可继承(接口,标准出管道.写端,'标准输出写端')
        管道工具.设可继承(接口,标准误管道.写端,'标准错误写端')
        启动信息=Win32指针工具.分配启动信息()
        Win32指针工具.编码启动信息(启动信息,启动信息输入(abi.启动信息W大小,abi.使用标准句柄,标准入.读端,标准出管道.写端,标准误管道.写端))
        进程信息=Win32指针工具.分配进程信息()
        命令行=命令行工具.构建命令行(启动.命令,启动.参数)
        创建码=接口.createProcessAsUserW(令牌,None,命令行,None,None,1,0,None,启动.工作目录,启动信息,进程信息)
        if 创建码==0:
            #创建失败先关掉全部管道端，避免句柄泄漏
            win32码=接口.getLastError()
            接口.closeHandle(标准入.读端)
            接口.closeHandle(标准入.写端)
            接口.closeHandle(标准出管道.读端)
            接口.closeHandle(标准出管道.写端)
            接口.closeHandle(标准误管道.读端)
            接口.closeHandle(标准误管道.写端)
            Win32指针工具.抛Win32(接口,'CreateProcessAsUserW',win32码)
        进程信息输出=Win32指针工具.解码进程信息(进程信息)
        进程句柄=进程信息输出.hProcess
        线程句柄=进程信息输出.hThread
        if 进程句柄 is None or 线程句柄 is None:
            raise 访问控制错误(f'CreateProcessAsUserW 返回成功，但进程/线程句柄为空（pid {进程信息输出.dwProcessId}）')
        #宿主留下 stdout/stderr 读端；stdin 写端关掉，子进程立刻看到 EOF
        接口.closeHandle(标准入.读端)
        接口.closeHandle(标准出管道.写端)
        接口.closeHandle(标准误管道.写端)
        接口.closeHandle(标准入.写端)
        接口.closeHandle(线程句柄)
        原生=管道子进程(进程信息输出.dwProcessId,进程句柄,标准出管道.读端,标准误管道.读端)
        标准出=管道工具.排空管道(接口,原生.标准输出读)
        标准误=管道工具.排空管道(接口,原生.标准错误读)
        退出码=None
        def 等待()->子进程结果:
            nonlocal 退出码
            if 退出码 is None:
                退出码=进程等待工具.等待退出(接口,原生.进程)
            return 子进程结果(标准出,标准误,退出码)
        return 已生成进程(原生.进程号,等待)

    def 拆除(自身):
        '撤销可撤销（临时）授权，释放 SID，关闭令牌；常驻工作区 ACE 留下'
        接口=自身._api
        if 接口 is None:
            return
        #先撤临时 ACE、关令牌、释放 SID，再一次性报告清理失败
        失败列表=[]
        if 自身._manageDacls:
            for 路径,sid指针 in 自身._grantedPaths:
                try:
                    ACL工具.撤销写入(接口,路径,sid指针)
                except BaseException as 错误:
                    失败列表.append(错误)
        for 标签,sid指针 in (('工作区写入 SID',自身._writeSidPtr),('临时写入 SID',自身._tempWriteSidPtr)):
            SID释放工具.尽力释放SID(接口,sid指针,标签,失败列表)
        令牌=自身._token
        if 令牌 is not None:
            try:
                if 接口.closeHandle(令牌)==0:
                    Win32指针工具.抛上次错误(接口,'CloseHandle','受限令牌')
            except BaseException as 错误:
                失败列表.append(错误)
        for sid指针 in 自身._sidAllocations[:]:
            自身._sidAllocations.remove(sid指针)
            SID释放工具.尽力释放SID(接口,sid指针,'初始化时的 SID 分配',失败列表)
        自身._api=None
        自身._token=None
        自身._writeSidPtr=None
        自身._tempWriteSidPtr=None
        自身._grantedPaths=[]
        if len(失败列表)>0:
            raise 聚合错误(失败列表,'AclSandbox 拆除完成，另有 '+str(len(失败列表))+' 项清理失败')

__all__=[
    'ACL沙箱','ACL写入授权','聚合错误','写入SID工具',
    '路径边界工具',
]
