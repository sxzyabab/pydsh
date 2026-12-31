'受限进程 spawn：stdio 用匿名管道，STARTUPINFOW 带 STARTF_USESTDHANDLES，在受限令牌下 CreateProcessAsUserW，然后排空管道并等待退出'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from dataclasses import dataclass
lazy import re,time,ctypes
lazy from .ffi import Win32指针工具
lazy from . import win32_abi as abi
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

class 命令行工具:
    'CreateProcess 命令行的引用与拼接'

    @staticmethod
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

    @staticmethod
    def 构建命令行(程序:str,参数列表:list)->str:
        '从程序加 argv 建成 CreateProcess 解析的那一条命令行'
        return ' '.join(命令行工具.引用参数(参数项) for 参数项 in [程序,*参数列表])

class 管道工具:
    '匿名管道的创建、继承位与排空'

    @staticmethod
    def 创建管道(接口:Win32绑定表)->管道端:
        '创建一对匿名管道端'
        读槽=Win32指针工具.分配指针槽()
        写槽=Win32指针工具.分配指针槽()
        if 接口.createPipe(读槽,写槽,None,0)==0:
            Win32指针工具.抛上次错误(接口,'CreatePipe')
        读=Win32指针工具.解码指针(读槽)
        写=Win32指针工具.解码指针(写槽)
        if 读 is None or 写 is None:
            Win32指针工具.抛上次错误(接口,'CreatePipe','空管道句柄')
        return 管道端(读,写)

    @staticmethod
    def 设可继承(接口:Win32绑定表,句柄:object,标签:str):
        '打开句柄继承位'
        if 接口.setHandleInformation(句柄,abi.句柄可继承,abi.句柄可继承)==0:
            Win32指针工具.抛上次错误(接口,'SetHandleInformation',标签)

    @staticmethod
    def 排空管道(接口:Win32绑定表,句柄:object)->bytes:
        '经非阻塞 PeekNamedPipe 轮询把一个管道读端排空成 bytes'
        块列表=[]
        while True:
            读出字节槽=Win32指针工具.分配无符号32()
            可用槽=Win32指针工具.分配无符号32()
            剩余槽=Win32指针工具.分配无符号32()
            窥探=接口.peekNamedPipe(句柄,None,0,读出字节槽,可用槽,剩余槽)
            if 窥探==0:
                win32码=接口.getLastError()
                if win32码==abi.错误管道断开 or win32码==abi.错误无数据:#子进程已经关掉写端
                    break
                Win32指针工具.抛上次错误(接口,'PeekNamedPipe','排空失败，已读取 '+str(len(块列表))+' 块之后')
            可用=Win32指针工具.解码无符号32(可用槽)
            if 可用>0:
                块=bytearray(可用)
                块视图=(ctypes.c_ubyte*可用).from_buffer(块)
                读槽=Win32指针工具.分配无符号32()
                if 接口.readFile(句柄,块视图,可用,读槽,None)==0:
                    Win32指针工具.抛上次错误(接口,'ReadFile','排空失败，已读取 '+str(len(块列表))+' 块之后')
                块列表.append(bytes(块[0:Win32指针工具.解码无符号32(读槽)]))
            time.sleep(0.001)#让出 1ms，避免忙轮询
        接口.closeHandle(句柄)
        return b''.join(块列表)

class 进程等待工具:
    '等待受限子进程退出并取回退出码'

    @staticmethod
    def 等待退出(接口:Win32绑定表,进程:object)->int:
        '等待进程退出并返回其退出码'
        等待结果=接口.waitForSingleObject(进程,abi.无限等待)
        if 等待结果==0xFFFFFFFF:
            Win32指针工具.抛上次错误(接口,'WaitForSingleObject')
        退出码槽=Win32指针工具.分配无符号32()
        if 接口.getExitCodeProcess(进程,退出码槽)==0:
            Win32指针工具.抛上次错误(接口,'GetExitCodeProcess')
        接口.closeHandle(进程)
        return Win32指针工具.解码无符号32(退出码槽)
