'在宿主上跑一条第三方 CLI，带超时与输出上限'
import os,subprocess,threading,time

__all__=['命令执行器']

标准错误尾=4096
最大输出=1048576
授权超时毫秒=600000

class 命令执行器:
    '按绝对路径跑一条 CLI，不经 shell'
    def __init__(自身,程序名,可执行,命令超时毫秒):
        自身.程序名=程序名
        自身.可执行=可执行
        自身.命令超时毫秒=命令超时毫秒
        自身.进行中=set()
        自身.已拆=False
        自身.锁=threading.Lock()

    def 运行(自身,命令标识,参数,等待用户=False,行回调=None):
        '跑到退出；stdout 最多 1MiB，stderr 留末 4KiB'
        #已拆除则拒绝；等人授权时改用更长超时
        if 自身.已拆:
            raise RuntimeError(自身.程序名+': executor disposed')
        超时=授权超时毫秒 if 等待用户 else 自身.命令超时毫秒
        try:
            进程=subprocess.Popen(
                [自身.可执行,*参数],
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )
        except OSError as 错误:
            raise RuntimeError(自身.程序名+': could not start '+自身.可执行+': '+str(错误)) from 错误
        with 自身.锁:
            自身.进行中.add(进程)
        #两路输出在后台线程里读
        出盒={'文本':'','超限':False}
        误盒={'文本':'','块':[]}
        def 读出():
            try:
                while True:
                    块=进程.stdout.read(65536)
                    if not 块:
                        break
                    文=块.decode('utf-8','replace')
                    if 行回调 is not None:
                        for 行 in 文.splitlines():
                            行回调('stdout',行)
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
                        for 行 in 文.splitlines():
                            行回调('stderr',行)
                    误盒['块'].append(文)
                    while sum(len(x.encode('utf-8')) for x in 误盒['块'])>标准错误尾 and len(误盒['块'])>1:
                        误盒['块'].pop(0)
            except OSError:
                pass
        出线程=threading.Thread(target=读出,daemon=True)
        误线程=threading.Thread(target=读误,daemon=True)
        出线程.start()
        误线程.start()
        #到点杀进程；超时或 stdout 超限则失败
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
            raise RuntimeError(自身.程序名+': '+命令标识+' timed out')
        if 出盒['超限']:
            raise RuntimeError(自身.程序名+': '+命令标识+' stdout exceeds 1 MiB')
        return {
            'exitCode':进程.returncode,
            'stdout':出盒['文本'],
            'stderr':''.join(误盒['块']),
        }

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
