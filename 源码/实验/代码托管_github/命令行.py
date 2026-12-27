'在宿主上运行 gh。子进程只继承擦洗后的环境，并且不交互'
from __future__ import annotations
from collections.abc import Callable as 可调用
from typing import TYPE_CHECKING as 仅类型检查
import subprocess,threading,time
from ...子进程.子进程 import 擦洗父环境
if 仅类型检查:
    from .配置 import github配置

__all__=['命令不可用错误','命令超时错误','命令输出超限错误','建立运行器']

class 命令不可用错误(Exception):
    'gh 可执行文件无法启动，例如没有安装'

class 命令超时错误(Exception):
    '一次调用超过 timeoutMs。进程继续跑到自己结束'

class 命令输出超限错误(Exception):
    '一路输出超过 maxOutputBytes。进程继续跑到自己结束'

def 去掉末尾换行(文本:str)->str:
    '去掉末尾一个换行，与 gh 运行器交付的标准输出一致'
    if 文本.endswith('\n'):
        文本=文本[:-1]
    if 文本.endswith('\r'):
        文本=文本[:-1]
    return 文本

def 建立运行器(配置:github配置)->可调用:
    '按可执行文件和限额构造 gh 运行器'
    命令=配置.命令
    超时毫秒=配置.超时毫秒
    上限=配置.最大输出字节

    def 读取流(流:object,盒子:dict,进程:object):
        '读一路输出。超过上限只记下来，继续把进程剩下的输出读完'
        数据=bytearray()
        try:
            while True:
                数据块=流.read(65536)
                if not 数据块:
                    break
                if len(数据)+len(数据块)>上限:
                    盒子['超限']=True
                    continue
                数据.extend(数据块)
        except OSError:
            pass
        finally:
            盒子['数据']=bytes(数据)
            try:
                流.close()
            except OSError:
                pass

    def 运行(参数:list,信号:object,输入:str|bytes|None=None)->dict:
        '跑一次 gh 并等到退出码。参数按字面传递，不经 shell'
        #关掉提示和更新通知，分页器和颜色也不开
        命令名='gh' if len(参数)==0 else 'gh '+参数[0]
        环境=擦洗父环境()
        环境['GH_PROMPT_DISABLED']='1'
        环境['GH_NO_UPDATE_NOTIFIER']='1'
        环境['GH_PAGER']=''
        环境['NO_COLOR']='1'
        环境['CLICOLOR']='0'
        #起进程并并行读两路输出；超限只标记，剩下的继续读完
        try:
            进程=subprocess.Popen(
                [命令,*参数],
                stdin=subprocess.DEVNULL if 输入 is None else subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                env=环境,
            )
        except OSError as 错误:
            raise 命令不可用错误('gh 无法启动：'+str(错误)) from 错误
        出盒={'数据':b'','超限':False}
        误盒={'数据':b'','超限':False}
        出线程=threading.Thread(target=读取流,args=(进程.stdout,出盒,进程),daemon=True)
        误线程=threading.Thread(target=读取流,args=(进程.stderr,误盒,进程),daemon=True)
        出线程.start()
        误线程.start()
        if 输入 is not None:
            def 写入():
                '把评审 JSON 写进标准输入后关掉'
                try:
                    正文=输入.encode('utf-8') if isinstance(输入,str) else 输入
                    进程.stdin.write(正文)
                    进程.stdin.close()
                except OSError:
                    try:
                        进程.stdin.close()
                    except OSError:
                        pass
            threading.Thread(target=写入,daemon=True).start()
        #等到退出；超时、超限或没有退出码按失败抛
        开始=time.monotonic()
        超时了=False
        while 进程.poll() is None:
            if not 超时了 and (time.monotonic()-开始)*1000>=超时毫秒:
                超时了=True
            try:
                进程.wait(0.02)
            except subprocess.TimeoutExpired:
                pass
        进程.wait()
        出线程.join()
        误线程.join()
        if 超时了:
            raise 命令超时错误(命令名+' 在 '+str(超时毫秒)+' 毫秒后超时')
        if 出盒['超限'] or 误盒['超限']:
            raise 命令输出超限错误(命令名+' 的输出超过了 maxOutputBytes')
        if 进程.returncode is None:
            raise 命令不可用错误('gh 无法启动：进程结束时没有退出码')
        return {
            'exitCode':进程.returncode,
            'stdout':去掉末尾换行(出盒['数据'].decode('utf-8','replace')),
            'stderr':去掉末尾换行(误盒['数据'].decode('utf-8','replace')),
        }

    return 运行
