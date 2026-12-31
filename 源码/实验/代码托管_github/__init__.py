'为代码托管注册表登记 GitHub 提供方，通过宿主上的 GitHub CLI 读取拉取请求'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import subprocess,threading,time
lazy from ...子进程.子进程 import 父环境工具
lazy from .命令行 import 命令不可用错误,命令超时错误,命令输出超限错误,命令输出工具
lazy from .提供方 import github提供方
lazy from . import (
    网址,
    查询,
    评审,
    命令行,
    提供方,
    配置,
)
lazy from .配置 import github配置
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['代码托管_github插件','github配置']


class 代码托管_github插件:
    '向代码托管注册 GitHub 提供方'
    依赖=['forge']
    Config=github配置

    def __init__(自身,上下文:上下文,配置值:github配置):
        '记下上下文与已校验配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        部署配置=自身.配置值
        配置=部署配置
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
            环境=父环境工具.擦洗父环境()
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
                'stdout':命令输出工具.去掉末尾换行(出盒['数据'].decode('utf-8','replace')),
                'stderr':命令输出工具.去掉末尾换行(误盒['数据'].decode('utf-8','replace')),
            }

        运行器=运行
        实现=github提供方(运行器,部署配置.宿主,部署配置.最大输出字节)
        自身.上下文.forge.注册({
            'forge':'github',
            'repositoryFromRemote':实现.从远端找仓库,
            'changeRequestFromUrl':实现.从网址找变更请求,
            'changeRequestUrl':实现.变更请求网址,
            'fetch':实现.抓取,
            'fetchChecks':实现.抓取检查,
            'findByHead':实现.按头查找,
            'markReady':实现.标为可评审,
            'merge':实现.合并,
            'diff':实现.差异,
            'fileText':实现.文件文本,
            'fileUrl':实现.文件网址,
            'readiness':实现.就绪,
            'submitReview':实现.提交评审,
        })

default=代码托管_github插件
