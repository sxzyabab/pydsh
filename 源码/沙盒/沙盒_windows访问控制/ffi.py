'Win32 ACL 沙盒后端的惰性 ctypes 绑定'
from __future__ import annotations
lazy import ctypes#Win32 FFI
lazy from ctypes import wintypes#Windows类型
lazy from .异常 import Win32错误,访问控制错误#带API名与错误码的失败、布局错误
lazy from . import win32_abi as abi#头文件探针钉死的尺寸与常量

class 启动信息输入:#stdio相关字段
    '写入已清零 STARTUPINFOW 的字段子集'
    def __init__(自身,cb:int,dwFlags:int,hStdInput:object,hStdOutput:object,hStdError:object):#记下字段
        '记下结构尺寸、旗标与标准句柄'
        自身.cb=cb#结构尺寸
        自身.dwFlags=dwFlags#STARTF_*标志
        自身.hStdInput=hStdInput#标准输入
        自身.hStdOutput=hStdOutput#标准输出
        自身.hStdError=hStdError#标准错误

class 进程信息输出:#CreateProcessAsUserW交出的句柄与id
    '解码后的 PROCESS_INFORMATION'
    def __init__(自身,hProcess:object,hThread:object,dwProcessId:int,dwThreadId:int):#记下字段
        '记下句柄与 id'
        自身.hProcess=hProcess#进程句柄
        自身.hThread=hThread#主线程句柄
        自身.dwProcessId=dwProcessId#进程id
        自身.dwThreadId=dwThreadId#线程id

class STARTUPINFOW(ctypes.Structure):#与winbase.h对齐
    'STARTUPINFOW 布局；尺寸对照 abi.启动信息W大小 断言'
    _fields_=(
        ('cb',wintypes.DWORD),#结构尺寸
        ('lpReserved',wintypes.LPWSTR),#保留
        ('lpDesktop',wintypes.LPWSTR),#桌面
        ('lpTitle',wintypes.LPWSTR),#标题
        ('dwX',wintypes.DWORD),#窗口X
        ('dwY',wintypes.DWORD),#窗口Y
        ('dwXSize',wintypes.DWORD),#窗口宽
        ('dwYSize',wintypes.DWORD),#窗口高
        ('dwXCountChars',wintypes.DWORD),#缓冲列
        ('dwYCountChars',wintypes.DWORD),#缓冲行
        ('dwFillAttribute',wintypes.DWORD),#填充属性
        ('dwFlags',wintypes.DWORD),#STARTF_*
        ('wShowWindow',wintypes.WORD),#ShowWindow
        ('cbReserved2',wintypes.WORD),#保留2长度
        ('lpReserved2',ctypes.POINTER(ctypes.c_ubyte)),#保留2
        ('hStdInput',wintypes.HANDLE),#stdin
        ('hStdOutput',wintypes.HANDLE),#stdout
        ('hStdError',wintypes.HANDLE),#stderr
    )#字段结束

class PROCESS_INFORMATION(ctypes.Structure):#与processthreadsapi.h对齐
    'PROCESS_INFORMATION 布局；尺寸对照 abi.进程信息大小 断言'
    _fields_=(
        ('hProcess',wintypes.HANDLE),#进程句柄
        ('hThread',wintypes.HANDLE),#主线程句柄
        ('dwProcessId',wintypes.DWORD),#进程id
        ('dwThreadId',wintypes.DWORD),#线程id
    )#字段结束

if ctypes.sizeof(STARTUPINFOW)!=abi.启动信息W大小:#ctypes算出的尺寸必须贴合头文件探针
    raise 访问控制错误(
        f'STARTUPINFOW 布局不符：ctypes 算出 {ctypes.sizeof(STARTUPINFOW)}，头探针说是 {abi.启动信息W大小}')#加载失败
if ctypes.sizeof(PROCESS_INFORMATION)!=abi.进程信息大小:#同上
    raise 访问控制错误('PROCESS_INFORMATION 布局不符：ctypes 算出 '+str(ctypes.sizeof(PROCESS_INFORMATION))+'，头探针说是 '+str(abi.进程信息大小))#加载失败

class Win32指针工具:
    'Win32 指针、槽与结构编解码'

    @staticmethod
    def 是否空指针(值:object)->bool:
        '对 NULL 指针为真（None 或 0）'
        return 值 is None or 值==0

    @staticmethod
    def 是否无效句柄(句柄:object)->bool:
        '对 CreateFileW 的 INVALID_HANDLE_VALUE 失败标记为真'
        if Win32指针工具.是否空指针(句柄):
            return True
        return 句柄==0xFFFFFFFFFFFFFFFF or 句柄==-1#INVALID_HANDLE_VALUE 与 -1

    @staticmethod
    def 分配指针槽()->object:
        '分配一个指针大小的槽（给 `T **` 出参）'
        return ctypes.c_void_p()

    @staticmethod
    def 分配无符号32()->object:
        '分配一个 uint32 槽'
        return ctypes.c_uint32(0)

    @staticmethod
    def 编码无符号32(槽:object,值:int):
        '把一个 uint32 值写入槽指针'
        槽.value=值&0xFFFFFFFF

    @staticmethod
    def 解码指针(槽:object)->object|None:
        '解码指针大小槽里存的指针（NULL 变成 None）'
        值=槽.value
        if Win32指针工具.是否空指针(值):
            return None
        return 值

    @staticmethod
    def 解码无符号32(槽:object)->int:
        '在槽指针处解码一个 uint32'
        return int(槽.value)

    @staticmethod
    def 指针地址(指针:object)->int:
        '把指针转成其数值地址（用于原始结构打包）'
        if 指针 is None:
            return 0
        return int(指针)

    @staticmethod
    def 分配字节(长度:int)->object:
        '分配一块原始字节（用于 SID 拷贝和变长数组）'
        return (ctypes.c_ubyte*长度)()

    @staticmethod
    def 解码缓冲内指针(缓冲:object,偏移:int)->object|None:
        '解码 `缓冲[偏移]` 处内存里存的指针值'
        视图=memoryview(缓冲)[偏移:偏移+8]
        地址=int.from_bytes(视图,'little')
        if Win32指针工具.是否空指针(地址):
            return None
        return 地址

    @staticmethod
    def 解码偏移无符号8(指针:object,偏移:int)->int:
        '在原生指针加字节偏移处解码一个 uint8'
        return ctypes.c_ubyte.from_address(int(指针)+偏移).value

    @staticmethod
    def 解码偏移无符号16(指针:object,偏移:int)->int:
        '在原生指针加字节偏移处解码一个 uint16'
        return ctypes.c_uint16.from_address(int(指针)+偏移).value

    @staticmethod
    def 解码偏移无符号32(指针:object,偏移:int)->int:
        '在原生指针加字节偏移处解码一个 uint32'
        return ctypes.c_uint32.from_address(int(指针)+偏移).value

    @staticmethod
    def 同SID于(左字节:object,左偏移:int,右字节:object,右偏移:int)->bool:
        '经有界偏移读取逐字段比较两个 SID'
        左修订=Win32指针工具.解码偏移无符号8(左字节,左偏移)
        右修订=Win32指针工具.解码偏移无符号8(右字节,右偏移)
        if 左修订!=右修订:
            return False
        左个数=Win32指针工具.解码偏移无符号8(左字节,左偏移+1)
        右个数=Win32指针工具.解码偏移无符号8(右字节,右偏移+1)
        if 左个数!=右个数 or 左个数>abi.最大子权威:#个数越界就当不相等
            return False
        for 下标 in range(6):#IdentifierAuthority 是 6 字节
            if Win32指针工具.解码偏移无符号8(左字节,左偏移+2+下标)!=Win32指针工具.解码偏移无符号8(右字节,右偏移+2+下标):
                return False
        for 下标 in range(左个数):
            if Win32指针工具.解码偏移无符号32(左字节,左偏移+8+下标*4)!=Win32指针工具.解码偏移无符号32(右字节,右偏移+8+下标*4):
                return False
        return True

    @staticmethod
    def 分配启动信息()->STARTUPINFOW:
        '分配一个已清零的 STARTUPINFOW'
        return STARTUPINFOW()

    @staticmethod
    def 编码启动信息(启动信息:STARTUPINFOW,字段:启动信息输入):
        '把与 stdio 相关的字段写入已清零的 STARTUPINFOW'
        启动信息.cb=字段.cb
        启动信息.dwFlags=字段.dwFlags
        启动信息.hStdInput=字段.hStdInput
        启动信息.hStdOutput=字段.hStdOutput
        启动信息.hStdError=字段.hStdError

    @staticmethod
    def 分配进程信息()->PROCESS_INFORMATION:
        '分配一个已清零的 PROCESS_INFORMATION'
        return PROCESS_INFORMATION()

    @staticmethod
    def 解码进程信息(进程信息:PROCESS_INFORMATION)->进程信息输出:
        '在 CreateProcessAsUserW 之后解码 PROCESS_INFORMATION'
        进程=进程信息.hProcess
        线程=进程信息.hThread
        if Win32指针工具.是否空指针(进程):
            进程=None
        if Win32指针工具.是否空指针(线程):
            线程=None
        return 进程信息输出(进程,线程,进程信息.dwProcessId,进程信息.dwThreadId)

    @staticmethod
    def 绑定表()->Win32绑定表:
        '解析惰性 Win32 绑定'
        global _缓存
        if _缓存 is not None:
            return _缓存
        _缓存=Win32绑定表()
        return _缓存

    @staticmethod
    def 解析绑定()->Win32绑定表:
        '解析惰性 Win32 绑定。底层加载是同步的'
        return Win32指针工具.绑定表()

    @staticmethod
    def 同步解析绑定()->Win32绑定表:
        '同步解析惰性 Win32 绑定'
        return Win32指针工具.绑定表()

    @staticmethod
    def 错误文本(接口:Win32绑定表,win32码:int)->str:
        '经 FormatMessageW 把 Win32 错误码变成可读文本'
        缓冲=ctypes.create_unicode_buffer(512)
        长度=接口.formatMessageW(abi.格式化系统消息|abi.格式化忽略插入,None,win32码,0,缓冲,512,None)
        if 长度==0:
            return ''
        return 缓冲.value.strip()

    @staticmethod
    def 抛上次错误(接口:Win32绑定表,名称:str,细节:str|None=None):
        '为 BOOL 风格 API 失败抛出 Win32Error'
        win32码=接口.getLastError()#必须立刻读，下一调用会盖掉它
        raise Win32错误(名称,win32码,细节 if 细节 is not None else Win32指针工具.错误文本(接口,win32码))

    @staticmethod
    def 抛Win32(接口:Win32绑定表,名称:str,win32码:int,细节:str|None=None):
        '为返回 Win32 码的 API 抛出 Win32Error'
        raise Win32错误(名称,win32码,细节 if 细节 is not None else Win32指针工具.错误文本(接口,win32码))

class Win32绑定表:#按用途分组的stdcall
    '惰性 ctypes 绑定表：ACL 后端用到的每一个 Win32 调用'
    def __init__(自身):
        '加载 kernel32/advapi32 并绑定全部调用'
        #这两份 DLL 的 restype 在这一次加载上钉死
        核=ctypes.WinDLL('kernel32',use_last_error=True)
        安=ctypes.WinDLL('advapi32',use_last_error=True)
        自身._核=核#记下
        自身._安=安#记下
        核.OpenProcess.restype=wintypes.HANDLE#按pid打开进程
        核.OpenProcess.argtypes=[wintypes.DWORD,wintypes.BOOL,wintypes.DWORD]
        安.OpenProcessToken.restype=wintypes.BOOL#打开进程令牌
        安.OpenProcessToken.argtypes=[wintypes.HANDLE,wintypes.DWORD,ctypes.POINTER(wintypes.HANDLE)]
        核.CloseHandle.restype=wintypes.BOOL#关句柄
        核.CloseHandle.argtypes=[wintypes.HANDLE]
        核.GetLastError.restype=wintypes.DWORD#上一错误码
        核.GetLastError.argtypes=[]#无参
        核.FormatMessageW.restype=wintypes.DWORD#格式化系统消息
        核.FormatMessageW.argtypes=[wintypes.DWORD,wintypes.LPCVOID,wintypes.DWORD,wintypes.DWORD,wintypes.LPWSTR,wintypes.DWORD,wintypes.LPVOID]
        核.LocalAlloc.restype=ctypes.c_void_p#本地堆分配
        核.LocalAlloc.argtypes=[wintypes.UINT,ctypes.c_size_t]
        核.LocalFree.restype=ctypes.c_void_p#本地堆释放
        核.LocalFree.argtypes=[ctypes.c_void_p]
        安.ConvertStringSidToSidW.restype=wintypes.BOOL#SDDL→SID
        安.ConvertStringSidToSidW.argtypes=[wintypes.LPCWSTR,ctypes.POINTER(ctypes.c_void_p)]
        安.CreateWellKnownSid.restype=wintypes.BOOL#知名SID
        安.CreateWellKnownSid.argtypes=[ctypes.c_int,ctypes.c_void_p,ctypes.c_void_p,ctypes.POINTER(wintypes.DWORD)]
        安.IsValidSid.restype=wintypes.BOOL#SID是否合法
        安.IsValidSid.argtypes=[ctypes.c_void_p]
        安.GetLengthSid.restype=wintypes.DWORD#SID字节长度
        安.GetLengthSid.argtypes=[ctypes.c_void_p]
        安.CopySid.restype=wintypes.BOOL#拷SID
        安.CopySid.argtypes=[wintypes.DWORD,ctypes.c_void_p,ctypes.c_void_p]
        安.GetTokenInformation.restype=wintypes.BOOL#读令牌信息
        安.GetTokenInformation.argtypes=[wintypes.HANDLE,ctypes.c_int,ctypes.c_void_p,wintypes.DWORD,ctypes.POINTER(wintypes.DWORD)]
        安.SetTokenInformation.restype=wintypes.BOOL#写令牌信息
        安.SetTokenInformation.argtypes=[wintypes.HANDLE,ctypes.c_int,ctypes.c_void_p,wintypes.DWORD]
        安.CreateRestrictedToken.restype=wintypes.BOOL#造受限令牌
        安.CreateRestrictedToken.argtypes=[wintypes.HANDLE,wintypes.DWORD,wintypes.DWORD,ctypes.c_void_p,wintypes.DWORD,ctypes.c_void_p,wintypes.DWORD,ctypes.c_void_p,ctypes.POINTER(wintypes.HANDLE)]
        安.SetEntriesInAclW.restype=wintypes.DWORD#往ACL加ACE
        安.SetEntriesInAclW.argtypes=[wintypes.ULONG,ctypes.c_void_p,ctypes.c_void_p,ctypes.POINTER(ctypes.c_void_p)]
        安.SetNamedSecurityInfoW.restype=wintypes.DWORD#写命名对象安全描述符
        安.SetNamedSecurityInfoW.argtypes=[wintypes.LPWSTR,ctypes.c_int,wintypes.DWORD,ctypes.c_void_p,ctypes.c_void_p,ctypes.c_void_p,ctypes.c_void_p]
        安.GetNamedSecurityInfoW.restype=wintypes.DWORD#读命名对象安全描述符
        安.GetNamedSecurityInfoW.argtypes=[wintypes.LPWSTR,ctypes.c_int,wintypes.DWORD,ctypes.POINTER(ctypes.c_void_p),ctypes.POINTER(ctypes.c_void_p),ctypes.POINTER(ctypes.c_void_p),ctypes.POINTER(ctypes.c_void_p),ctypes.POINTER(ctypes.c_void_p)]
        #文件、管道、进程和作业从这里开始
        核.GetTempPathW.restype=wintypes.DWORD#临时目录
        核.GetTempPathW.argtypes=[wintypes.DWORD,wintypes.LPWSTR]
        核.CreateFileW.restype=wintypes.HANDLE#打开/创建文件
        核.CreateFileW.argtypes=[wintypes.LPCWSTR,wintypes.DWORD,wintypes.DWORD,ctypes.c_void_p,wintypes.DWORD,wintypes.DWORD,wintypes.HANDLE]
        核.LockFileEx.restype=wintypes.BOOL#字节范围锁
        核.LockFileEx.argtypes=[wintypes.HANDLE,wintypes.DWORD,wintypes.DWORD,wintypes.DWORD,wintypes.DWORD,ctypes.c_void_p]
        核.UnlockFileEx.restype=wintypes.BOOL#解锁
        核.UnlockFileEx.argtypes=[wintypes.HANDLE,wintypes.DWORD,wintypes.DWORD,wintypes.DWORD,ctypes.c_void_p]
        核.CreatePipe.restype=wintypes.BOOL#匿名管道
        核.CreatePipe.argtypes=[ctypes.POINTER(wintypes.HANDLE),ctypes.POINTER(wintypes.HANDLE),ctypes.c_void_p,wintypes.DWORD]
        核.SetHandleInformation.restype=wintypes.BOOL#句柄继承标志
        核.SetHandleInformation.argtypes=[wintypes.HANDLE,wintypes.DWORD,wintypes.DWORD]
        安.CreateProcessAsUserW.restype=wintypes.BOOL#以用户令牌创建进程
        安.CreateProcessAsUserW.argtypes=[wintypes.HANDLE,wintypes.LPCWSTR,wintypes.LPWSTR,ctypes.c_void_p,ctypes.c_void_p,wintypes.BOOL,wintypes.DWORD,ctypes.c_void_p,wintypes.LPCWSTR,ctypes.POINTER(STARTUPINFOW),ctypes.POINTER(PROCESS_INFORMATION)]
        核.SetEnvironmentVariableW.restype=wintypes.BOOL#设环境变量
        核.SetEnvironmentVariableW.argtypes=[wintypes.LPCWSTR,wintypes.LPCWSTR]
        核.ReadFile.restype=wintypes.BOOL#读文件/管道
        核.ReadFile.argtypes=[wintypes.HANDLE,ctypes.c_void_p,wintypes.DWORD,ctypes.POINTER(wintypes.DWORD),ctypes.c_void_p]
        核.PeekNamedPipe.restype=wintypes.BOOL#窥管道积压
        核.PeekNamedPipe.argtypes=[wintypes.HANDLE,ctypes.c_void_p,wintypes.DWORD,ctypes.POINTER(wintypes.DWORD),ctypes.POINTER(wintypes.DWORD),ctypes.POINTER(wintypes.DWORD)]
        核.WaitForSingleObject.restype=wintypes.DWORD#等句柄
        核.WaitForSingleObject.argtypes=[wintypes.HANDLE,wintypes.DWORD]
        核.GetExitCodeProcess.restype=wintypes.BOOL#读退出码
        核.GetExitCodeProcess.argtypes=[wintypes.HANDLE,ctypes.POINTER(wintypes.DWORD)]
        核.ResumeThread.restype=wintypes.DWORD#恢复挂起线程
        核.ResumeThread.argtypes=[wintypes.HANDLE]
        核.CreateJobObjectW.restype=wintypes.HANDLE#作业对象
        核.CreateJobObjectW.argtypes=[ctypes.c_void_p,wintypes.LPCWSTR]
        核.SetInformationJobObject.restype=wintypes.BOOL#设作业限制
        核.SetInformationJobObject.argtypes=[wintypes.HANDLE,ctypes.c_int,ctypes.c_void_p,wintypes.DWORD]
        核.AssignProcessToJobObject.restype=wintypes.BOOL#进程进作业
        核.AssignProcessToJobObject.argtypes=[wintypes.HANDLE,wintypes.HANDLE]
        核.TerminateProcess.restype=wintypes.BOOL#杀进程
        核.TerminateProcess.argtypes=[wintypes.HANDLE,wintypes.UINT]
        核.SetConsoleCtrlHandler.restype=wintypes.BOOL#Ctrl+C处理
        核.SetConsoleCtrlHandler.argtypes=[ctypes.c_void_p,wintypes.BOOL]
        核.GetStdHandle.restype=wintypes.HANDLE#标准句柄
        核.GetStdHandle.argtypes=[wintypes.DWORD]
    def openProcess(自身,desiredAccess:int,inheritHandle:int,pid:int)->object:
        '按 pid 打开进程'
        return 自身._核.OpenProcess(desiredAccess,inheritHandle,pid)

    def openProcessToken(自身,process:object,desiredAccess:int,tokenHandle:object)->int:
        '打开进程令牌'
        return 自身._安.OpenProcessToken(process,desiredAccess,ctypes.byref(tokenHandle))

    def closeHandle(自身,handle:object)->int:
        '关句柄'
        return 自身._核.CloseHandle(handle)

    def getLastError(自身)->int:
        '上一错误码'
        return ctypes.get_last_error()#必须立刻读，下一调用会盖掉它

    def formatMessageW(自身,flags:int,source:object,messageId:int,languageId:int,buffer:object,size:int,args:object)->int:
        '格式化系统消息'
        return 自身._核.FormatMessageW(flags,source,messageId,languageId,buffer,size,args)

    def localAlloc(自身,flags:int,bytes_:int)->object:
        '本地堆分配'
        return 自身._核.LocalAlloc(flags,bytes_)

    def localFree(自身,memory:object)->object:
        '本地堆释放'
        return 自身._核.LocalFree(memory)

    def convertStringSidToSidW(自身,stringSid:str,sid:object)->int:
        'SDDL → SID'
        return 自身._安.ConvertStringSidToSidW(stringSid,ctypes.byref(sid))

    def createWellKnownSid(自身,type_:int,domainSid:object,sid:object,size:object)->int:
        '知名 SID'
        return 自身._安.CreateWellKnownSid(type_,domainSid,sid,ctypes.byref(size))

    def isValidSid(自身,sid:object)->int:
        'SID 是否合法'
        return 自身._安.IsValidSid(sid)

    def getLengthSid(自身,sid:object)->int:
        'SID 字节长度'
        return 自身._安.GetLengthSid(sid)

    def copySid(自身,length:int,destination:object,source:object)->int:
        '拷 SID'
        return 自身._安.CopySid(length,destination,source)

    def getTokenInformation(自身,token:object,cls:int,info:object,length:int,needed:object)->int:
        '读令牌信息'
        缓冲=None if info is None else ctypes.cast(info,ctypes.c_void_p)
        return 自身._安.GetTokenInformation(token,cls,缓冲,length,ctypes.byref(needed))

    def setTokenInformation(自身,token:object,cls:int,info:object,length:int)->int:
        '写令牌信息'
        return 自身._安.SetTokenInformation(token,cls,ctypes.cast(info,ctypes.c_void_p),length)

    def createRestrictedToken(自身,existing:object,flags:int,disableCount:int,disableSids:object,deletePrivilegeCount:int,privilegesToDelete:object,restrictCount:int,restrictingSids:object,newToken:object)->int:
        '造受限令牌'
        return 自身._安.CreateRestrictedToken(existing,flags,disableCount,disableSids,deletePrivilegeCount,privilegesToDelete,restrictCount,restrictingSids,ctypes.byref(newToken))

    def setEntriesInAclW(自身,count:int,entries:object,oldAcl:object,newAcl:object)->int:
        '往 ACL 加 ACE'
        if entries is None:
            条目指针=None
        elif isinstance(entries,(bytearray,bytes)):
            视图=(ctypes.c_ubyte*len(entries)).from_buffer(entries if isinstance(entries,bytearray) else bytearray(entries))
            条目指针=ctypes.cast(视图,ctypes.c_void_p)
        else:
            条目指针=ctypes.cast(entries,ctypes.c_void_p)
        return 自身._安.SetEntriesInAclW(count,条目指针,oldAcl,ctypes.byref(newAcl))

    def setNamedSecurityInfoW(自身,path:str,objectType:int,information:int,owner:object,group:object,dacl:object,sacl:object)->int:
        '写命名对象安全描述符'
        return 自身._安.SetNamedSecurityInfoW(path,objectType,information,owner,group,dacl,sacl)

    def getNamedSecurityInfoW(自身,path:str,objectType:int,information:int,owner:object,group:object,dacl:object,sacl:object,descriptor:object)->int:
        '读命名对象安全描述符'
        return 自身._安.GetNamedSecurityInfoW(path,objectType,information,ctypes.byref(owner),ctypes.byref(group),ctypes.byref(dacl),ctypes.byref(sacl),ctypes.byref(descriptor))

    def getTempPathW(自身,length:int,buffer:object)->int:
        '临时目录'
        return 自身._核.GetTempPathW(length,buffer)

    def createFileW(自身,fileName:str,desiredAccess:int,shareMode:int,attributes:object,creationDisposition:int,flagsAndAttributes:int,templateFile:object)->object:
        '打开/创建文件'
        return 自身._核.CreateFileW(fileName,desiredAccess,shareMode,attributes,creationDisposition,flagsAndAttributes,templateFile)

    def lockFileEx(自身,file:object,flags:int,reserved:int,bytesLow:int,bytesHigh:int,overlapped:object)->int:
        '字节范围锁'
        return 自身._核.LockFileEx(file,flags,reserved,bytesLow,bytesHigh,overlapped)

    def unlockFileEx(自身,file:object,reserved:int,bytesLow:int,bytesHigh:int,overlapped:object)->int:
        '解锁'
        return 自身._核.UnlockFileEx(file,reserved,bytesLow,bytesHigh,overlapped)

    def createPipe(自身,readHandle:object,writeHandle:object,attributes:object,size:int)->int:
        '匿名管道'
        return 自身._核.CreatePipe(ctypes.byref(readHandle),ctypes.byref(writeHandle),attributes,size)

    def setHandleInformation(自身,handle:object,mask:int,flags:int)->int:
        '句柄继承标志'
        return 自身._核.SetHandleInformation(handle,mask,flags)

    def createProcessAsUserW(自身,token:object,applicationName:object,commandLine:str,processAttributes:object,threadAttributes:object,inheritHandles:int,creationFlags:int,environment:object,currentDirectory:object,startupInfo:object,processInfo:object)->int:
        '以用户令牌创建进程'
        命令=ctypes.create_unicode_buffer(commandLine)#CreateProcess 会改写这条缓冲
        return 自身._安.CreateProcessAsUserW(token,applicationName,命令,processAttributes,threadAttributes,inheritHandles,creationFlags,environment,currentDirectory,ctypes.byref(startupInfo),ctypes.byref(processInfo))

    def setEnvironmentVariableW(自身,name:str,value:object)->int:
        '设环境变量'
        return 自身._核.SetEnvironmentVariableW(name,value)

    def readFile(自身,file:object,buffer:object,count:int,bytesRead:object,overlapped:object)->int:
        '读文件/管道'
        return 自身._核.ReadFile(file,ctypes.cast(buffer,ctypes.c_void_p),count,ctypes.byref(bytesRead),overlapped)

    def peekNamedPipe(自身,pipe:object,buffer:object,size:int,bytesRead:object,totalAvail:object,leftThisMessage:object)->int:
        '窥管道积压'
        return 自身._核.PeekNamedPipe(pipe,buffer,size,ctypes.byref(bytesRead),ctypes.byref(totalAvail),ctypes.byref(leftThisMessage))

    def waitForSingleObject(自身,handle:object,milliseconds:int)->int:
        '等句柄'
        return 自身._核.WaitForSingleObject(handle,milliseconds)

    def getExitCodeProcess(自身,process:object,exitCode:object)->int:
        '读退出码'
        return 自身._核.GetExitCodeProcess(process,ctypes.byref(exitCode))

    def resumeThread(自身,thread:object)->int:
        '恢复挂起线程'
        return 自身._核.ResumeThread(thread)

    def createJobObjectW(自身,attributes:object,name:object)->object:
        '作业对象'
        return 自身._核.CreateJobObjectW(attributes,name)

    def setInformationJobObject(自身,job:object,cls:int,information:object,length:int)->int:
        '设作业限制'
        return 自身._核.SetInformationJobObject(job,cls,ctypes.cast(information,ctypes.c_void_p),length)

    def assignProcessToJobObject(自身,job:object,process:object)->int:
        '进程进作业'
        return 自身._核.AssignProcessToJobObject(job,process)

    def terminateProcess(自身,process:object,exitCode:int)->int:
        '杀进程'
        return 自身._核.TerminateProcess(process,exitCode)

    def setConsoleCtrlHandler(自身,handler:object,add:int)->int:
        'Ctrl+C 处理'
        return 自身._核.SetConsoleCtrlHandler(handler,add)

    def getStdHandle(自身,stdHandle:int)->object:
        '标准句柄'
        return 自身._核.GetStdHandle(stdHandle&0xFFFFFFFF)

_缓存=None

