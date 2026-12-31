'在会话的权限和执行世界里跑只读 Git'
from __future__ import annotations
lazy import re
lazy import threading
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ....工具.线程调度 import 线程调度器
lazy from ....工具.超时 import 超时原因
lazy from ....沙盒.沙盒策略 import 政策解析请求
lazy from .解析 import 排列基准分支,解析名称,解析远端,解析顶层
lazy from ....文件系统.文件系统 import 解析选项
lazy from ....子进程.子进程 import 启动规格,三路输入输出,收集模式,进程环境
if 仅类型检查:
    from ....依赖.cordis import 上下文
    from ....内核.会话 import 会话
    from ....沙盒.沙盒策略 import 沙箱政策

__all__=['检查检出','列出分支','判断有分支','创建目录内git','输出过大']


class 输出过大(Exception):
    '一条 Git 命令的标准输出超过上限'
    def __init__(自身,消息:str):
        '记下说明'
        super().__init__(消息)
        自身.name='GitOutputTooLarge'


清空键=(
    'GIT_DIR','GIT_WORK_TREE','GIT_COMMON_DIR','GIT_INDEX_FILE','GIT_OBJECT_DIRECTORY',
    'GIT_ALTERNATE_OBJECT_DIRECTORIES','GIT_CONFIG','GIT_CONFIG_PARAMETERS','GIT_CONFIG_COUNT',
    'GIT_CEILING_DIRECTORIES','GIT_PREFIX','GIT_SHALLOW_FILE','GIT_GRAFT_FILE',
    'GIT_REPLACE_REF_BASE','GIT_ATTR_SOURCE',
)
前缀=('--no-optional-locks','-c','core.hooksPath=/dev/null','-c','core.fsmonitor=false')
不是检出=re.compile(r'not a git repository|must be run in a work tree',re.I)
超时码='FORGE_PANEL_GIT_TIMEOUT'


def 读取首行(文本:str)->str:
    '第一行非空诊断。没有则给固定说明'
    for 诊断行 in 文本.splitlines():
        修剪=诊断行.strip()
        if len(修剪)>0:
            return 修剪
    return 'no diagnostic'


def 跑git(上下文:上下文,配置:dict,政策:沙箱政策,目录:str,名称:str,参数:list,信号:object,允许退出码:tuple,覆盖:dict)->dict:
    '跑一条 Git 子命令。墙钟到点只记下超时，等进程自己结束后再抛；退出码不对或输出被截断也抛'
    超时了=None
    已收尾=False

    def 到期():
        '墙钟到点只记下超时'
        nonlocal 超时了#改超时记录
        if 已收尾:
            return
        if 超时了 is None:
            超时了=超时原因(超时码,配置['gitTimeoutMs'])

    定时=线程调度器.排期(配置['gitTimeoutMs'],到期)
    try:
        程序=上下文.subprocess.解析可执行文件(配置['gitCommand'],None,None)
        命令=[程序]+list(前缀)+list(参数)
        #危险全权直接跑，其余交给沙箱包一层
        if 政策.模式=='danger-full-access':
            包装=命令
        else:
            隔离政策={
                'mode':政策.模式,
                'workspaceRoot':政策.工作区根,
                'additionalWritableRoots':政策.附加可写根,
                'sessionId':政策.会话号,
            }
            包装=上下文.sandbox.隔离(命令,隔离政策,None)['argv']
        #清掉会改仓库位置的 Git 变量，覆盖项写成编号配置
        子环境={}
        for 环境键 in 清空键:
            子环境[环境键]=None
        子环境['GIT_TERMINAL_PROMPT']='0'
        子环境['GIT_OPTIONAL_LOCKS']='0'
        子环境['GIT_NO_LAZY_FETCH']='1'
        子环境['LC_ALL']='C'
        覆盖项=list(覆盖.items())
        子环境['GIT_CONFIG_COUNT']=str(len(覆盖项))
        序号=0
        for 配置键,配置值 in 覆盖项:
            子环境['GIT_CONFIG_KEY_'+str(序号)]=配置键
            子环境['GIT_CONFIG_VALUE_'+str(序号)]=配置值
            序号=序号+1
        #等退出事实写下后，按退出码和截断收结果
        句柄=上下文.subprocess.启动(启动规格(
            tuple(包装),
            目录,
            三路输入输出('ignore',收集模式(配置['maxOutputBytes']),收集模式(配置['maxOutputBytes'])),
            配置['graceMs'],
            进程环境.从原始(子环境),
        ))
        try:
            句柄.完成.wait()#等退出事实写下
            结局=句柄.退出事实[0]#退出码和信号
            已收尾=True
            if 超时了 is not None:
                raise 超时了
            收集=句柄.收集
            标准出=收集.标准输出.自偏移读取(0)
            标准误=收集.标准错误.自偏移读取(0)
            退出码=结局.退出码
            if 退出码 is None or 退出码 not in 允许退出码:
                标记=结局.信号 if 结局.信号 is not None else 退出码
                raise RuntimeError('git '+名称+' 失败（'+str(标记)+'）：'+读取首行(标准误.文本))
            if 标准出.有损:
                raise 输出过大('git '+名称+' output exceeds maxOutputBytes')
            return {'stdout':标准出.文本,'stderr':标准误.文本,'exitCode':退出码}
        finally:
            句柄.等待退出()#等进程自己结束
    finally:
        定时()


def 创建目录内git(上下文:上下文,配置:dict,会话:会话,目录:str,信号:object)->可调用:
    '把 Git 绑定到这一次会话和目录。每条命令都用这份沙箱政策'
    政策=上下文.sandboxPolicy.解析(政策解析请求(会话))

    def git(名称:str,参数:list,允许退出码:tuple|None=None,覆盖:dict|None=None)->dict:
        '跑一条子命令'
        if 允许退出码 is None:
            允许退出码=(0,)
        if 覆盖 is None:
            覆盖={}
        return 跑git(上下文,配置,政策,目录,名称,参数,信号,允许退出码,覆盖)

    return git


def 并行收齐(信号:object,启动:可调用)->list:
    '并行读取。每一路都跑完，第一路失败在全部结束后抛出'
    错误盒={'错误':None}
    互斥锁=threading.Lock()
    函数表=启动(None)
    结果=[None]*len(函数表)

    def 跑一路(下标:int,函数:可调用):
        '跑一路，失败只记第一次'
        try:
            结果[下标]=函数()
        except BaseException as 错误:
            with 互斥锁:
                if 错误盒['错误'] is None:
                    错误盒['错误']=错误

    线程=[]
    for 下标,函数 in enumerate(函数表):
        工作线程=threading.Thread(target=跑一路, args=(下标,函数), daemon=True); 工作线程.start()
        线程.append(工作线程)
    for 工作线程 in 线程:
        工作线程.join()
    if 错误盒['错误'] is not None:
        raise 错误盒['错误']
    return 结果


def 读取当前分支(git:可调用)->str|None:
    '检出的分支。分离 HEAD 时是 None'
    头结果=git('symbolic-ref',['symbolic-ref','--quiet','--short','HEAD'],(0,1))
    if 头结果['exitCode']!=0:
        return None
    return 解析名称(头结果['stdout'])


def 读取缩写提交(git:可调用)->str|None:
    '缩写的 HEAD。还没有提交时是 None'
    头结果=git('head',['rev-parse','--short','HEAD'],(0,128))
    if 头结果['exitCode']!=0:
        return None
    return 解析名称(头结果['stdout'])


def 规范目录(上下文:上下文,目录:str,路径:str,信号:object)->str:
    'Git 打出的目录收成工作目录服务用的规范进程路径'
    return 上下文.fs.进程路径(上下文.fs.解析(路径,解析选项(目录)))


def 检查检出(上下文:上下文,配置:dict,会话:会话,目录:str,信号:object)->dict|None:
    '检查目录所在的检出。不在 Git 检出里则 None'
    git=创建目录内git(上下文,配置,会话,目录,信号)
    顶层结果=git('rev-parse',['rev-parse','--show-toplevel'],(0,128))
    if 顶层结果['exitCode']!=0:
        if 不是检出.search(顶层结果['stderr']) is not None:
            return None
        raise RuntimeError('git rev-parse 失败：'+读取首行(顶层结果['stderr']))

    def 启动(融合信号:object)->list:
        '并行读公共目录、Git 目录、分支、提交、上游和远端'
        并行=创建目录内git(上下文,配置,会话,目录,融合信号)

        def 读取根目录()->str:
            '顶层目录'
            return 规范目录(上下文,目录,解析顶层(顶层结果['stdout']),融合信号)

        def 公共()->str:
            '仓库共用的 Git 目录'
            输出=并行('common-dir',['rev-parse','--path-format=absolute','--git-common-dir'])
            return 规范目录(上下文,目录,解析顶层(输出['stdout']),融合信号)

        def git目录()->str:
            '这次检出自己的 Git 目录'
            输出=并行('git-dir',['rev-parse','--path-format=absolute','--git-dir'])
            return 规范目录(上下文,目录,解析顶层(输出['stdout']),融合信号)

        def 分支()->str|None:
            '当前分支'
            return 读取当前分支(并行)

        def 提交()->str|None:
            '缩写提交'
            return 读取缩写提交(并行)

        def 上游()->dict:
            '跟踪的上游'
            return 并行('upstream',['rev-parse','--abbrev-ref','--symbolic-full-name','@{upstream}'],(0,128))

        def 远端()->dict:
            '远端列表'
            return 并行('remote',['remote','-v'])

        return [读取根目录,公共,git目录,分支,提交,上游,远端]

    根目录,公共,git目录,分支,提交,上游,远端=并行收齐(信号,启动)
    return {
        'checkout':{
            'root':根目录,
            'branch':分支,
            'linked':git目录!=公共,
            'commit':提交,
        },
        'commonDir':公共,
        'upstream':解析名称(上游['stdout']) if 上游['exitCode']==0 else None,
        'remotes':解析远端(远端['stdout']),
    }


def 列出分支(上下文:上下文,配置:dict,会话:会话,目录:str,上限:int,信号:object)->dict:
    '当前检出能当作工作树基准的本地分支。当前分支在前'
    def 启动(融合信号:object)->list:
        '并行读当前分支和按提交时间排列的本地分支'
        git=创建目录内git(上下文,配置,会话,目录,融合信号)

        def 当前()->str|None:
            '当前分支'
            return 读取当前分支(git)

        def 引用()->dict:
            '最近提交的本地分支'
            return git('for-each-ref',[
                'for-each-ref','--sort=-committerdate','--count='+str(上限),
                '--format=%(refname:lstrip=2)','refs/heads/',
            ])

        return [当前,引用]

    当前,引用=并行收齐(信号,启动)
    return {'current':当前,'branches':排列基准分支(当前,引用['stdout'],上限)}


def 判断有分支(上下文:上下文,配置:dict,会话:会话,仓库根:str,分支:str,信号:object)->bool:
    '源仓库里还有没有这条本地分支'
    git=创建目录内git(上下文,配置,会话,仓库根,信号)
    引用=git('show-ref',['show-ref','--verify','--quiet','refs/heads/'+分支],(0,1))
    return 引用['exitCode']==0
