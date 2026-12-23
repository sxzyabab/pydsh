'''热重载交给 werkzeug 的 reloader，不自建监督进程。本文件不导入 pydsh，调用方按路径加载，父进程按显式文件列表重启。'''
from __future__ import annotations
import os
from collections.abc import Callable as 可调用

__all__=['监视后缀','监视间隔秒','源码根','源码文件','装上']

监视后缀=('.py','.js')#只认这两种。日志与字节码缓存不算，否则重启会自己触发自己
监视间隔秒=1#stat 方式每次采样的间隔。再短只会多占 CPU


def 源码根()->str:
    '源码组目录。本文件在 源码/测试支持/插件调试ui 下，往上两层就是它'
    目录=os.path.dirname(os.path.abspath(__file__))
    for _序号 in range(2):
        目录=os.path.dirname(目录)
    return 目录


def 源码文件(根:str)->list:
    '源码根下全部要监视的文件，跳过字节码缓存目录'
    结果=[]
    for 目录,子目录表,文件表 in os.walk(根):
        子目录表[:]=[名 for 名 in 子目录表 if 名!='__pycache__']
        for 文件名 in 文件表:
            if 文件名.endswith(监视后缀):
                结果.append(os.path.join(目录,文件名))
    return 结果


def 装上(主函数:可调用,入口脚本:str):
    '把主函数交给 werkzeug reloader。父进程循环监视，重启时另起一份跑主函数'
    from werkzeug._reloader import run_with_reloader#定义处。serving 也从这里导入它
    根=源码根()
    监视面=[os.path.abspath(入口脚本)]#入口脚本本身不在模块表里
    监视面.extend(源码文件(根))
    print('热重载已开启，监视 '+根+'（'+str(len(监视面))+' 个文件）',flush=True)
    run_with_reloader(主函数,extra_files=监视面,interval=监视间隔秒,reloader_type='stat')
