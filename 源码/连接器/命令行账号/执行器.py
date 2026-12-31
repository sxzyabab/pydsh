'在宿主上跑一条第三方 CLI，带超时与输出上限'
from __future__ import annotations
lazy import subprocess,threading,time
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类

__all__=['命令执行器','命令结果']

标准错误尾=4096
最大输出=1048576
授权超时毫秒=600000


@数据类(frozen=True)
class 命令结果:
    '一条 CLI 跑完后的退出码与输出'
    退出码:int
    标准输出:str
    标准错误:str


class 命令执行器:
    '按绝对路径跑一条 CLI，不经 shell'
    def __init__(自身,程序名:str,可执行:str,命令超时毫秒:int):
        自身.程序名=程序名
        自身.可执行=可执行
        自身.命令超时毫秒=命令超时毫秒
        自身.进行中=set()
        自身.已拆=False
        自身.锁=threading.Lock()

    def 运行(自身,命令标识:str,参数:list,等待用户:bool=False,行回调:可调用|None=None)->命令结果:
        '跑到退出；stdout 最多 1MiB，stderr 留末 4KiB'
        if 自身.已拆:
            raise RuntimeError(f'{自身.程序名}：执行器已经拆除')
        超时=授权超时毫秒 if 等待用户 else 自身.命令超时毫秒
        try:
            进程=subprocess.Popen(
                [自身.可执行,*参数],
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )
        except OSError as 错误:
            raise RuntimeError(f'{自身.程序名}：无法启动 {自身.可执行}：{错误}') from 错误
        with 自身.锁:
            自身.进行中.add(进程)
        出盒={'文本':'','超限':False}
        误盒={'块':[]}
        def 读出():
            try:
                while True:
                    块=进程.stdout.read(65536)
                    if not 块:
                        break
                    文=块.decode('utf-8','replace')
                    if 行回调 is not None:
                        for 一行 in 文.splitlines():
                            行回调('stdout',一行)
                    if len(出盒['文本'].encode('utf-8'))+len(块)>最大输出:
                        出盒['超限']=True
                        continue
                    出盒['文本']+=文
            except OSError:
                pass
        def 读误():
            try:
                while True:
                    块=进程.stderr.read(65536)
                    if not 块:
                        break
                    文=块.decode('utf-8','replace')
                    if 行回调 is not None:
                        for 一行 in 文.splitlines():
                            行回调('stderr',一行)
                    误盒['块'].append(文)
                    while sum(len(片段.encode('utf-8')) for 片段 in 误盒['块'])>标准错误尾 and len(误盒['块'])>1:
                        误盒['块'].pop(0)
            except OSError:
                pass
        出线程=threading.Thread(target=读出,daemon=True)
        误线程=threading.Thread(target=读误,daemon=True)
        出线程.start()
        误线程.start()
        开始=time.monotonic()
        超时了=False
        try:
            while 进程.poll() is None:
                if (time.monotonic()-开始)*1000>=超时:
                    超时了=True
                    try:
                        进程.kill()
                    except OSError:
                        pass
                    break
                try:
                    进程.wait(0.05)
                except subprocess.TimeoutExpired:
                    pass
            进程.wait()
            出线程.join()
            误线程.join()
        finally:
            with 自身.锁:
                自身.进行中.discard(进程)
        if 超时了:
            raise RuntimeError(f'{自身.程序名}：{命令标识} 超时')
        if 出盒['超限']:
            raise RuntimeError(f'{自身.程序名}：{命令标识} 的标准输出超过 1 MiB')
        return 命令结果(进程.returncode,出盒['文本'],''.join(误盒['块']))

    def 拆除(自身):
        '杀掉还在跑的进程'
        自身.已拆=True
        with 自身.锁:
            表=list(自身.进行中)
        for 进程 in 表:
            try:
                进程.kill()
            except OSError:
                pass
