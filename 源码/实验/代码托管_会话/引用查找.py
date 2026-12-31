'在 shell 的执行世界里解析未写明宿主的 CLI 引用，只把确认过的网址写进日志'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import json,re,threading
lazy from ...命令.命令 import 命令请求
lazy from ...沙盒.沙盒策略 import 政策解析请求
lazy from .命令 import 命令工具
lazy from .引用 import 引用工具
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['引用查找工具']

确认网址=re.compile(r'^https?://[^\s/]+/[^\s/]+/[^\s/]+/pull/[1-9]\d*/?$',re.ASCII)


class 引用查找工具:
    '观察前台 bash 并在 shell 世界里确认未写明宿主的引用'

    @staticmethod
    def 观察引用(上下文:上下文,超时毫秒:int,记录:可调用):
        """观察已完成的前台 bash。查找用同一个 shell、工作目录、托管环境和常设沙箱。
        失败只记警告。取消和销毁都不改已有绑定。重放不查找"""
        任务=set()
        锁=threading.Lock()
        def 应用(作用域:上下文,_配置:object=None):
            '依赖就绪后听工具结果，卸下时等完查找'
            def 装停止():
                '卸下时等进行中的查找结束'
                def 拆():
                    '等线程结束'
                    with 锁:
                        全部=list(任务)
                    for 线程 in 全部:
                        if 线程 is not threading.current_thread():
                            线程.join()
                return 拆
            作用域.副作用(装停止,'forge-session: stop reference lookups')
            def 工具结果(派发对象:object,执行:object,结果:object):
                '成功的前台 bash 才可能要查'
                待查=引用查找工具.待查引用(执行,结果)
                if 待查 is None:
                    return
                def 工作():
                    '逐条查找'
                    try:
                        引用查找工具.跑查找(作用域,超时毫秒,执行,待查,记录)
                    except Exception as 错误:
                        作用域.日志.警告('forge-session：查找 PR 引用失败；请用完整的 PR 网址绑定：'+引用查找工具.失败文本(错误))
                    finally:
                        with 锁:
                            任务.discard(threading.current_thread())
                线程=threading.Thread(target=工作,daemon=True)
                with 锁:
                    任务.add(线程)
                线程.start()
            作用域.监听('tools/result',工具结果)
        上下文.依赖启动(['tools','shell','shellEnv'],应用)

    @staticmethod
    def 失败文本(错误:object)->str:
        '异常取消息，其他值取文本'
        if isinstance(错误,BaseException):
            return str(错误)
        return str(错误)

    @staticmethod
    def 待查引用(执行:object,结果:object)->dict|None:
        '返回要跑的查找命令和工作目录。不该查时返回 None'
        #不是成功的前台 bash 就不查
        if not isinstance(执行,dict) or not isinstance(结果,dict):
            return None
        if 执行.工具名!='bash' or 执行.智能体 is None or 执行.父令牌 is not None or 结果.get('isError'):
            return None
        参数=执行.参数
        if not isinstance(参数,dict) or not isinstance(参数.get('command'),str):
            return None
        壳=结果.get('value')
        if not isinstance(壳,dict):
            return None
        if 壳.get('kind')!='foreground' or not isinstance(壳.get('cwd'),str):
            return None
        if 壳.get('exitCode')!=0 or 壳.get('signal') is not None or 壳.get('timedOut') is not False or 壳.get('aborted') is not False:
            return None
        文本块=[]
        内容=结果.get('content')
        if isinstance(内容,list):
            for 内容块 in 内容:
                if isinstance(内容块,dict) and 内容块.get('type')=='text' and isinstance(内容块.get('text'),str):
                    文本块.append(内容块['text'])
        #输出里已经有完整网址，或没有只读查找，也不查
        if len(命令工具.自身变更请求网址('\n'.join(文本块)))>0:
            return None
        查找=[]
        for 引用 in 引用工具.解析gh引用(参数['command']):
            if 引用['lookup'] is not None:
                查找.append(引用['lookup'])
        if len(查找)==0:
            return None
        return {'cwd':壳['cwd'],'查找':查找}

    @staticmethod
    def 跑查找(作用域:上下文,超时毫秒:int,执行:object,待查:dict,记录:可调用):
        '用调用当时的 shell 世界执行只读 gh，确认网址后交给记录回调'
        for 命令文本 in 待查['查找']:
            政策=作用域.get('sandboxPolicy')
            沙箱政策=None
            if 政策 is not None:
                沙箱政策=政策.解析(政策解析请求(执行.智能体.session))
            请求=命令请求(
                命令文本,待查['cwd'],超时毫秒,None,沙箱政策,None,None,None,
                作用域.shellEnv.收集(执行),
            )
            句柄=作用域.shell.执行(作用域.shell.解析(请求))
            输出=句柄.结果()
            if (输出.退出码!=0 or 输出.信号 is not None
                    or 输出.已超时 is True or 输出.已中止 is True or 输出.标准输出.截断 is True):
                raise RuntimeError('gh 没有返回完整且成功的引用查找')
            解析=json.loads(输出.标准输出.文本)
            网址=解析.get('url') if isinstance(解析,dict) else None
            if not isinstance(网址,str) or 确认网址.fullmatch(网址) is None:
                raise RuntimeError('gh 没有返回完整且成功的引用查找')
            记录(执行.智能体.session,网址)
