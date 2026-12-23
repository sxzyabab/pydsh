'受限进程 spawn：stdio 用匿名管道，STARTUPINFOW 带 STARTF_USESTDHANDLES，在受限令牌下 CreateProcessAsUserW，然后排空管道并等待退出'
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
from dataclasses import dataclass
import re,time,ctypes
from .ffi import (
    分配指针槽,
    分配进程信息,
    分配启动信息,
    分配无符号32,
    解码指针,
    解码进程信息,
    解码无符号32,
    编码启动信息,
    启动信息输入,
    是否空指针,
    抛上次错误,
    抛Win32,
)
from .异常 import 访问控制错误
from . import win32_abi as abi
if 仅类型检查:
    from .ffi import Win32绑定表

空白或引号=re.compile(r'[\s"]',re.ASCII)#CommandLineToArgvW 的 ASCII 空白与引号

@dataclass(frozen=True)
class 管道端:
    '匿名管道的读端和写端'
    读端:object
    写端:object

@dataclass(frozen=True)
class 管道子进程:
    '管道 stdio 下已创建的子进程。宿主留下标准输出和标准错误的读端'
    进程号:int
    进程:object
    标准输出读:object
    标准错误读:object

@dataclass(frozen=True)
class 继承子进程:
    '继承 stdio 下已创建的子进程，作业在关闭时杀掉进程树'
    进程号:int
    进程:object
    作业:object

@dataclass
class 进程启动:
    '交给 CreateProcessAsUserW 的命令、参数和工作目录'
    命令:str
    参数:list
    工作目录:str

def 引用参数(参数:str)->str:
    '按 CommandLineToArgvW 解析规则引用一个参数'
    if 参数=='':
        return '""'#空串必须成对引号
    if 空白或引号.search(参数) is None:
        return 参数
    引用串='"'
    下标=0
    while 下标<len(参数):
        反斜杠数=0
        while 下标<len(参数) and 参数[下标]=='\\':
            反斜杠数+=1
            下标+=1
        if 下标==len(参数):
            引用串+='\\'*(反斜杠数*2)#收尾反斜杠按规则加倍
        elif 参数[下标]=='"':
            引用串+='\\'*(反斜杠数*2+1)+'"'#引号前的反斜杠也加倍
            下标+=1
        else:
            引用串+='\\'*反斜杠数+参数[下标]
            下标+=1
    return 引用串+'"'

def 构建命令行(程序:str,参数列表:list)->str:
    '从程序加 argv 建成 CreateProcess 解析的那一条命令行'
    return ' '.join(引用参数(参数项) for 参数项 in [程序,*参数列表])

def 创建管道(接口:Win32绑定表)->管道端:
    '创建一对匿名管道端'
    读槽=分配指针槽()
    写槽=分配指针槽()
    if 接口.createPipe(读槽,写槽,None,0)==0:
        抛上次错误(接口,'CreatePipe')
    读=解码指针(读槽)
    写=解码指针(写槽)
    if 读 is None or 写 is None:
        抛上次错误(接口,'CreatePipe','空管道句柄')
    return 管道端(读,写)

def 设可继承(接口:Win32绑定表,句柄:object,标签:str):
    '打开句柄继承位'
    if 接口.setHandleInformation(句柄,abi.句柄可继承,abi.句柄可继承)==0:
        抛上次错误(接口,'SetHandleInformation',标签)

def 隔离生成(接口:Win32绑定表,令牌:object,选项:进程启动)->管道子进程:
    '在受限令牌下用管道 stdio 创建进程'
    #三路管道里，只让子进程要继承的那一端可继承
    标准入=创建管道(接口)
    标准出=创建管道(接口)
    标准误=创建管道(接口)
    设可继承(接口,标准入.读端,'标准输入读端')
    设可继承(接口,标准出.写端,'标准输出写端')
    设可继承(接口,标准误.写端,'标准错误写端')
    启动信息=分配启动信息()
    编码启动信息(启动信息,启动信息输入(abi.启动信息W大小,abi.使用标准句柄,标准入.读端,标准出.写端,标准误.写端))
    进程信息=分配进程信息()
    命令行=构建命令行(选项.命令,选项.参数)
    创建码=接口.createProcessAsUserW(令牌,None,命令行,None,None,1,0,None,选项.工作目录,启动信息,进程信息)
    if 创建码==0:
        #创建失败先关掉全部管道端，避免句柄泄漏
        win32码=接口.getLastError()
        接口.closeHandle(标准入.读端)
        接口.closeHandle(标准入.写端)
        接口.closeHandle(标准出.读端)
        接口.closeHandle(标准出.写端)
        接口.closeHandle(标准误.读端)
        接口.closeHandle(标准误.写端)
        抛Win32(接口,'CreateProcessAsUserW',win32码)
    信息=解码进程信息(进程信息)
    进程句柄=信息.hProcess
    线程句柄=信息.hThread
    if 进程句柄 is None or 线程句柄 is None:
        raise 访问控制错误(f'CreateProcessAsUserW 返回成功，但进程/线程句柄为空（pid {信息.dwProcessId}）')
    #宿主留下 stdout/stderr 读端；stdin 写端关掉，子进程立刻看到 EOF
    接口.closeHandle(标准入.读端)
    接口.closeHandle(标准出.写端)
    接口.closeHandle(标准误.写端)
    接口.closeHandle(标准入.写端)
    接口.closeHandle(线程句柄)
    return 管道子进程(信息.dwProcessId,进程句柄,标准出.读端,标准误.读端)

def 排空管道(接口:Win32绑定表,句柄:object)->bytes:
    '经非阻塞 PeekNamedPipe 轮询把一个管道读端排空成 bytes'
    块列表=[]
    while True:
        读出字节槽=分配无符号32()
        可用槽=分配无符号32()
        剩余槽=分配无符号32()
        窥探=接口.peekNamedPipe(句柄,None,0,读出字节槽,可用槽,剩余槽)
        if 窥探==0:
            win32码=接口.getLastError()
            if win32码==abi.错误管道断开 or win32码==abi.错误无数据:#子进程已经关掉写端
                break
            抛上次错误(接口,'PeekNamedPipe','排空失败，已读取 '+str(len(块列表))+' 块之后')
        可用=解码无符号32(可用槽)
        if 可用>0:
            块=bytearray(可用)
            块视图=(ctypes.c_ubyte*可用).from_buffer(块)
            读槽=分配无符号32()
            if 接口.readFile(句柄,块视图,可用,读槽,None)==0:
                抛上次错误(接口,'ReadFile','排空失败，已读取 '+str(len(块列表))+' 块之后')
            块列表.append(bytes(块[0:解码无符号32(读槽)]))
        time.sleep(0.001)#让出 1ms，避免忙轮询
    接口.closeHandle(句柄)
    return b''.join(块列表)

def 等待退出(接口:Win32绑定表,进程:object)->int:
    '等待进程退出并返回其退出码'
    等待结果=接口.waitForSingleObject(进程,abi.无限等待)
    if 等待结果==0xFFFFFFFF:
        抛上次错误(接口,'WaitForSingleObject')
    退出码槽=分配无符号32()
    if 接口.getExitCodeProcess(进程,退出码槽)==0:
        抛上次错误(接口,'GetExitCodeProcess')
    接口.closeHandle(进程)
    return 解码无符号32(退出码槽)

def 创建关闭即杀作业(接口:Win32绑定表)->object:
    '创建关闭即杀作业对象'
    作业=接口.createJobObjectW(None,None)
    if 是否空指针(作业):
        抛上次错误(接口,'CreateJobObjectW')
    信息=bytearray(abi.作业扩展限制大小)
    信息[abi.作业扩展限制旗标偏移:abi.作业扩展限制旗标偏移+4]=abi.关闭即杀作业.to_bytes(4,'little')#写入 LimitFlags
    信息视图=(ctypes.c_ubyte*len(信息)).from_buffer(信息)
    if 接口.setInformationJobObject(作业,abi.作业扩展限制类,信息视图,len(信息))==0:
        win32码=接口.getLastError()#先记下码，关句柄会盖掉它
        接口.closeHandle(作业)
        抛Win32(接口,'SetInformationJobObject',win32码)
    return 作业

def 隔离继承生成(接口:Win32绑定表,令牌:object,选项:进程启动)->继承子进程:
    '在受限令牌下创建进程，其 stdio 直通到调用方管道'
    #挂起创建前暂时打开标准句柄的继承位
    作业=创建关闭即杀作业(接口)
    标准入=接口.getStdHandle(abi.标准输入句柄)
    标准出=接口.getStdHandle(abi.标准输出句柄)
    标准误=接口.getStdHandle(abi.标准错误句柄)
    if 是否空指针(标准入) or 是否空指针(标准出) or 是否空指针(标准误):
        接口.closeHandle(作业)
        抛上次错误(接口,'GetStdHandle','空的标准句柄')
    def 使可继承(句柄:object,标签:str):
        if 接口.setHandleInformation(句柄,abi.句柄可继承,abi.句柄可继承)==0:
            抛上次错误(接口,'SetHandleInformation',标签+'（启用继承）')
    def 恢复继承(句柄:object):
        接口.setHandleInformation(句柄,abi.句柄可继承,0)#清继承位，失败故意不检查
    使可继承(标准入,'stdin')
    使可继承(标准出,'stdout')
    使可继承(标准误,'stderr')
    启动信息=分配启动信息()
    编码启动信息(启动信息,启动信息输入(abi.启动信息W大小,abi.使用标准句柄,标准入,标准出,标准误))
    进程信息=分配进程信息()
    命令行=构建命令行(选项.命令,选项.参数)
    创建码=接口.createProcessAsUserW(令牌,None,命令行,None,None,1,abi.挂起创建,None,选项.工作目录,启动信息,进程信息)
    #无论创建成败，都把继承位恢复回去
    恢复继承(标准入)
    恢复继承(标准出)
    恢复继承(标准误)
    if 创建码==0:
        win32码=接口.getLastError()
        接口.closeHandle(作业)
        抛Win32(接口,'CreateProcessAsUserW',win32码)
    信息=解码进程信息(进程信息)
    进程句柄=信息.hProcess
    线程句柄=信息.hThread
    if 进程句柄 is None or 线程句柄 is None:
        接口.closeHandle(作业)
        raise 访问控制错误(f'CreateProcessAsUserW 返回成功，但进程/线程句柄为空（pid {信息.dwProcessId}）')
    #先放进关闭即杀作业，再恢复被挂起的主线程
    if 接口.assignProcessToJobObject(作业,进程句柄)==0:
        win32码=接口.getLastError()
        接口.terminateProcess(进程句柄,1)
        接口.closeHandle(线程句柄)
        接口.closeHandle(进程句柄)
        接口.closeHandle(作业)
        抛Win32(接口,'AssignProcessToJobObject',win32码,'pid '+str(信息.dwProcessId))
    if 接口.resumeThread(线程句柄)==0xFFFFFFFF:
        win32码=接口.getLastError()
        接口.closeHandle(线程句柄)
        接口.closeHandle(进程句柄)
        接口.closeHandle(作业)#关掉作业会杀掉还挂着的进程
        抛Win32(接口,'ResumeThread',win32码,'pid '+str(信息.dwProcessId))
    接口.closeHandle(线程句柄)
    return 继承子进程(信息.dwProcessId,进程句柄,作业)
