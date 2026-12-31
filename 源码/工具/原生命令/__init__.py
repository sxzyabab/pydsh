from __future__ import annotations
lazy import os,subprocess,errno
lazy from .异常 import 原生命令错误,命令未找到,原生命令结果非法,原生命令不支持
__all__=[
    '原生命令工具','原生命令错误','命令未找到','原生命令结果非法','原生命令不支持',
    '路径打开工具','原生文件应用程序','打开原生文件应用程序','原生文件应用程序工具',
    '桌面条目工具',
]

class 原生命令工具:
    '宿主原生命令的失败附着与无 shell 运行'

    @staticmethod
    def 附着失败(消息:object,状态码:object,标准输出:object,标准错误:object,原因:object)->原生命令错误:
        '把退出/系统状态码与两路捕获输出挂到异常上'
        return 原生命令错误(消息,状态码,标准输出,标准错误,原因)

    @staticmethod
    def 运行原生命令(命令:str,参数列表:list,信号:object)->dict:
        '以 utf-8 和 Windows 隐藏方式运行宿主命令。argv 不是 shell 字符串，退出 0 才返回 stdout 与 stderr'
        参数表=list(参数列表)
        关键字={'stdout':subprocess.PIPE,'stderr':subprocess.PIPE,'shell':False,'text':True,'encoding':'utf-8'}
        if os.name=='nt':
            关键字['creationflags']=subprocess.CREATE_NO_WINDOW#对应 windowsHide:true
        try:
            进程=subprocess.Popen([命令]+参数表,**关键字)
        except FileNotFoundError as 错误:
            raise 命令未找到(str(错误),错误)
        except OSError as 错误:
            if 错误.errno==errno.ENOENT:
                raise 命令未找到(str(错误),错误)
            raise 原生命令工具.附着失败(str(错误),错误.errno,'','',错误)
        标准输出,标准错误=进程.communicate()
        if 标准输出 is None:
            标准输出=''
        if 标准错误 is None:
            标准错误=''
        if 进程.returncode==0:
            return {'stdout':标准输出,'stderr':标准错误}
        底层=原生命令错误('命令失败',进程.returncode,标准输出,标准错误,None)
        raise 原生命令工具.附着失败(str(底层),进程.returncode,标准输出,标准错误,底层)

lazy from .路径打开 import 路径打开工具
lazy from .文件应用 import 原生文件应用程序,打开原生文件应用程序
lazy from .类型 import 原生文件应用程序工具
lazy from .桌面条目 import 桌面条目工具
lazy from . import (
    文件应用,
    文件应用_linux,
    文件应用_windows,
    桌面条目,
    异常,
    类型,
    路径打开,
)
