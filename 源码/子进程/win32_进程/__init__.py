'''Win32 进程原语。本文件不绑 kernel32：管道、等待、排空走标准库 subprocess 与 os。'''
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy import os,time
lazy from subprocess import Popen,PIPE,DEVNULL
lazy from .异常 import Win32错误
lazy from . import (
    异常,
    控制标准流,
)

__all__=[
    '错误缓冲不足','Win32错误','分配指针槽','分配uint32','解码指针','解码uint32',
    '扩展win32进程绑定','是否空指针','抛上次错误','抛win32错误',
    '引用参数','构建命令行','生成继承作业进程','生成管道进程','等待进程退出','排空管道',
]

错误缓冲不足=122#ERROR_INSUFFICIENT_BUFFER
使用标准句柄=0x00000100#STARTF_USESTDHANDLES
使用显示窗口=0x00000001#STARTF_USESHOWWINDOW
隐藏窗口=0#SW_HIDE
句柄可继承=0x1#HANDLE_FLAG_INHERIT
无限等待=0xFFFFFFFF#INFINITE
挂起创建=0x4#CREATE_SUSPENDED
标准输入句柄=-10#STD_INPUT_HANDLE
标准输出句柄=-11#STD_OUTPUT_HANDLE
标准错误句柄=-12#STD_ERROR_HANDLE
格式化系统消息=0x00001000#FORMAT_MESSAGE_FROM_SYSTEM
格式化忽略插入=0x00000200#FORMAT_MESSAGE_IGNORE_INSERTS
管道断开错误=109#ERROR_BROKEN_PIPE
无数据错误=232#ERROR_NO_DATA
启动信息w大小=104#STARTUPINFOW_SIZE
进程信息大小=24#PROCESS_INFORMATION_SIZE
启动旗标偏移=60#x64 STARTUPINFOW.dwFlags
显示窗口偏移=64#x64 STARTUPINFOW.wShowWindow
保留2计数偏移=66#x64 STARTUPINFOW.cbReserved2
保留2指针偏移=72#x64 STARTUPINFOW.lpReserved2
标准输入句柄偏移=80#x64 STARTUPINFOW.hStdInput
标准输出句柄偏移=88#x64 STARTUPINFOW.hStdOutput
标准错误句柄偏移=96#x64 STARTUPINFOW.hStdError
无效句柄值=0xFFFFFFFFFFFFFFFF#CRT 无效句柄
无效描述符值=0xFFFFFFFFFFFFFFFE#UV_INVALID_FILE_DESCRIPTOR

缓存绑定=None
缓存进程表=None

class Win32进程工具:
    'Win32 进程原语里被多处使用的辅助'

    @staticmethod
    def 是否空指针(指针值:object)->bool:
        '指针是否为 null、未定义或地址零'
        return 指针值 is None or 指针值==0

    @staticmethod
    def 绑定()->dict:
        '获取缓存的绑定表'
        global 缓存绑定
        if 缓存绑定 is None:
            缓存绑定=获取绑定()
        return 缓存绑定

    @staticmethod
    def 引用参数(参数:str)->str:
        '按 CommandLineToArgvW 规则引用一个 argv 项'
        if 参数=='':
            return '""'
        if not any(字符 in 参数 for 字符 in ' \t\n\r"'):
            return 参数
        引用='"'
        索引=0
        while 索引<len(参数):
            反斜杠=0
            while 索引<len(参数) and 参数[索引]=='\\':
                反斜杠+=1
                索引+=1
            if 索引==len(参数):
                引用+='\\'*(反斜杠*2)
            elif 参数[索引]=='"':
                引用+='\\'*(反斜杠*2+1)+'"'
                索引+=1
            else:
                引用+='\\'*反斜杠+参数[索引]
                索引+=1
        return 引用+'"'

    @staticmethod
    def 写入整数(缓冲:bytearray,偏移:int,宽度:int,值:int):
        '按小端把整数写进缓冲'
        缓冲[偏移:偏移+宽度]=int(值).to_bytes(宽度,'little')

def 获取绑定()->dict:
    '本实现不加载 kernel32。非 Windows 当场拒绝'
    if os.name!='nt':
        raise Win32错误('platform',0,'win32-process 需要 Windows')
    return {'kernel32':None,'advapi32':None}

def 分配指针槽()->list:
    '分配一个指针槽。本实现用单元素列表承载'
    return [None]

def 分配uint32()->list:
    '分配一个 uint32 槽'
    return [0]

def 解码指针(输出槽:object)->object|None:
    '解码指针槽'
    if type(输出槽) is list:
        指针值=输出槽[0]
    else:
        指针值=输出槽
    return None if Win32进程工具.是否空指针(指针值) else 指针值

def 解码uint32(输出槽:object)->int:
    '解码 uint32 槽'
    if type(输出槽) is list:
        return int(输出槽[0])
    return int(输出槽)

def 错误文本(接口表:dict,win32码:int)->str:
    '没有 FormatMessage 时只交回错误码文本'
    return str(win32码)

def 抛上次错误(接口表:dict,名称:str,细节:str|None=None):
    '抛出当前失败'
    raise Win32错误(名称,0,细节 if 细节 is not None else 名称)

def 抛win32错误(接口表:dict,名称:str,win32码:int,细节:str|None=None):
    '抛出显式错误码'
    raise Win32错误(名称,win32码,细节 if 细节 is not None else 错误文本(接口表,win32码))

def 进程绑定()->dict:
    '构建基础进程绑定表。调用走本模块函数，不走 DLL'
    global 缓存进程表
    if 缓存进程表 is not None:
        return 缓存进程表
    Win32进程工具.绑定()
    缓存进程表={}
    return 缓存进程表

def 扩展win32进程绑定(创建扩展:可调用)->dict:
    '用调用方拥有的扩展合并绑定表'
    进程表=dict(进程绑定())
    进程表.update(创建扩展(Win32进程工具.绑定()))
    return 进程表

def 构建命令行(程序:str,参数列表:list)->str:
    '构建 CreateProcess 可接受的命令行'
    段=[Win32进程工具.引用参数(程序)]
    for 参数项 in 参数列表:
        段.append(Win32进程工具.引用参数(参数项))
    return ' '.join(段)

def 尽力关闭(接口表:dict,句柄:object):
    '尽力关闭句柄或流，忽略空句柄'
    if Win32进程工具.是否空指针(句柄):
        return
    if hasattr(句柄,'close'):
        句柄.close()

def 创建管道(接口表:dict,拥有:set)->dict:
    '创建匿名管道对并登记所有权'
    读端,写端=os.pipe()
    拥有.add(读端)
    拥有.add(写端)
    return {'read':读端,'write':写端}

def 编码启动信息(标准输入:object,标准输出:object,标准错误:object,保留2长度:int|None=None,保留2指针:object=None)->bytearray:
    '编码带 stdio 的 x64 STARTUPINFOW；可选 CRT 保留描述符表；隐藏控制台窗口'
    缓冲=bytearray(启动信息w大小)
    Win32进程工具.写入整数(缓冲,0,4,启动信息w大小)
    Win32进程工具.写入整数(缓冲,启动旗标偏移,4,使用标准句柄|使用显示窗口)
    Win32进程工具.写入整数(缓冲,显示窗口偏移,2,隐藏窗口)
    Win32进程工具.写入整数(缓冲,标准输入句柄偏移,8,int(标准输入) if 标准输入 is not None else 0)
    Win32进程工具.写入整数(缓冲,标准输出句柄偏移,8,int(标准输出) if 标准输出 is not None else 0)
    Win32进程工具.写入整数(缓冲,标准错误句柄偏移,8,int(标准错误) if 标准错误 is not None else 0)
    if 保留2长度 is not None:
        Win32进程工具.写入整数(缓冲,保留2计数偏移,2,保留2长度)
        Win32进程工具.写入整数(缓冲,保留2指针偏移,8,int(保留2指针) if 保留2指针 is not None else 0)
    return 缓冲

def 描述符句柄(描述符:int,标签:str)->int:
    '把 CRT 描述符换成 OS 句柄'
    import msvcrt
    句柄=msvcrt.get_osfhandle(描述符)
    if Win32进程工具.是否空指针(句柄) or 句柄==无效句柄值 or 句柄==无效描述符值 or 句柄==-1:
        raise Win32错误('uv_get_osfhandle',0,f'uv_get_osfhandle 为目标 {标签} 的 fd {描述符} 返回了无效句柄')
    return 句柄

def 创建受限进程(接口表:dict,选项:dict,命令行:str,创建标志:int,启动信息:object,进程信息:object):
    '本实现不走 CreateProcessAsUserW。调用方应改用生成管道进程或生成继承作业进程'
    raise Win32错误('CreateProcessAsUserW',0,'本实现不直接调用受限令牌创建进程')

def 生成管道进程(接口表:dict,选项:dict)->dict:
    '用匿名管道 stdout/stderr 与立即 stdin EOF 生成进程'
    命令=选项['command']
    参数=选项['args'] if 'args' in 选项 else []
    工作目录=选项['cwd'] if 'cwd' in 选项 else None
    环境=选项['env'] if 'env' in 选项 else None
    孩子=Popen([命令]+list(参数),cwd=工作目录,env=环境,stdin=DEVNULL,stdout=PIPE,stderr=PIPE)
    return {'pid':孩子.pid,'process':孩子,'stdoutRead':孩子.stdout,'stderrRead':孩子.stderr}

def 排空管道(接口表:dict,句柄:object)->bytes:
    '排空一路输出直到写端关闭'
    if hasattr(句柄,'read'):
        块列表=[]
        while True:
            块=句柄.read(65536)
            if not 块:
                break
            块列表.append(块)
        句柄.close()
        return b''.join(块列表)
    块列表=[]
    try:
        while True:
            块=os.read(句柄,65536)
            if not 块:
                break
            块列表.append(块)
        return b''.join(块列表)
    finally:
        os.close(句柄)

def 等待进程退出(接口表:dict,进程:object)->int|None:
    '等待进程退出并交回退出码'
    if hasattr(进程,'wait'):
        return 进程.wait()
    raise Win32错误('WaitForSingleObject',0,'等待目标不是本实现交出的进程')

def 创建关闭即杀作业(接口表:dict)->dict:
    '本实现没有 Job 对象。交回空作业标记，关闭它不会杀进程'
    return {'job':True}

def 生成继承作业进程(接口表:dict,选项:dict)->dict:
    '用标准库拉起子进程。没有 Job 句柄，关掉返回值不会杀进程'
    命令=选项['command']
    参数=选项['args'] if 'args' in 选项 else []
    工作目录=选项['cwd'] if 'cwd' in 选项 else None
    环境=选项['env'] if 'env' in 选项 else None
    孩子=Popen([命令]+list(参数),cwd=工作目录,env=环境,stdin=PIPE,stdout=PIPE,stderr=PIPE)
    return {'pid':孩子.pid,'process':孩子,'job':创建关闭即杀作业(接口表)}
