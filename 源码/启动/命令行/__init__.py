'命令行是启动器交给应用的参数面。命令可链式声明，应用就绪在启动成功后放行，onReady 这个方法名是 appReady 服务约定。'
from __future__ import annotations
from collections.abc import Callable as 可调用
from typing import TYPE_CHECKING as 仅类型检查
import argparse,sys,threading
from dataclasses import dataclass as 数据类
from . import 异常
from .异常 import 命令错误,启动错误
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['提供命令行','标准输入结束退出','解析命令行','命令','命令错误','启动错误','内部流','应用就绪']

@数据类(frozen=True)
class 位置声明:
    '一条位置参数。规格是 commander 写法，说明进帮助'
    规格:str
    说明:str

@数据类(frozen=True)
class 选项声明项:
    '一条选项。旗标是原串，说明进帮助'
    旗标:str
    说明:str

def 短横转驼峰(短横名:str)->str:
    '把短横名收成驼峰'
    名字分段=短横名.split('-')
    if len(名字分段)==0:
        return 短横名
    结果=名字分段[0]
    for 分段 in 名字分段[1:]:
        if len(分段)>0:
            结果=结果+分段[:1].upper()+分段[1:]
    return 结果

class 命令:
    '应用自己的命令：名称、说明、位置参数、选项。解析成功后跑动作'
    def __init__(自身):
        '建立空程序'
        自身.程序名='program'
        自身.描述文本=''
        自身.帮助选项=('-h','--help')
        自身.帮助说明='show this help'
        自身.位置参数=[]
        自身.选项声明=[]
        自身.帮助尾=''
        自身.动作=None
        自身.位置词=[]
        自身.解析出的选项={}
        自身.标准输出写入=None
        自身.标准错误写入=None
        自身.退出覆盖=False

    def 设置程序名(自身,新程序名:str|None=None)->str|命令:
        '读或设程序名；设时链式返回自身'
        if 新程序名 is None:
            return 自身.程序名
        自身.程序名=新程序名
        return 自身

    def 设置描述(自身,文本:str)->命令:
        '设描述并链式返回'
        自身.描述文本=文本
        return 自身

    def 设置帮助选项(自身,旗标:str,说明:str)->命令:
        '设帮助旗标与说明'
        部分=旗标.replace(' ','').split(',')
        自身.帮助选项=tuple(部分) if len(部分)>=2 else ('-h','--help')
        自身.帮助说明=说明
        return 自身

    def 添加位置参数(自身,规格:str,说明:str='')->命令:
        '声明位置参数（如 `[task...]`）'
        自身.位置参数.append(位置声明(规格,说明))
        return 自身

    def 添加选项(自身,旗标:str,说明:str='')->命令:
        '声明选项；可重复权威用 `<authority...>`'
        自身.选项声明.append(选项声明项(旗标,说明))
        return 自身

    def 追加帮助文本(自身,位置:str,文本:str)->命令:
        '在帮助后追加文本'
        if 位置=='after':#仅支持 after
            自身.帮助尾=文本
        return 自身

    def 设置动作(自身,回调:可调用)->命令:
        '登记解析成功后的同步 action'
        自身.动作=回调
        return 自身

    def 覆盖退出(自身)->命令:
        '把退出变成抛 `命令错误`'
        自身.退出覆盖=True
        return 自身

    def 配置输出(自身,选项:dict|None)->命令:
        '改写标准输出与标准错误写函数。选项是 dict'
        自身.标准输出写入=选项['writeOut'] if 选项 is not None and 'writeOut' in 选项 else None
        自身.标准错误写入=选项['writeErr'] if 选项 is not None and 'writeErr' in 选项 else None
        return 自身

    def 读取选项(自身)->dict:
        '返回解析出的选项映射'
        return dict(自身.解析出的选项)

    def 报告错误(自身,消息:str):
        '写出错误并按覆盖策略退出或抛错'
        def 默认写入错误(块:str):
            '写标准错误'
            sys.stderr.write(块)
        写出=自身.标准错误写入 if 自身.标准错误写入 is not None else 默认写入错误
        写出(消息 if 消息.endswith('\n') else 消息+'\n')
        if 自身.退出覆盖:
            raise 命令错误(消息,1)
        raise SystemExit(1)

    def 构建解析器(自身)->argparse.ArgumentParser:
        '按声明构造 ArgumentParser'
        解析器=argparse.ArgumentParser(prog=自身.程序名,description=自身.描述文本,add_help=False)#自管帮助
        短旗标=自身.帮助选项[0]
        长旗标=自身.帮助选项[1] if len(自身.帮助选项)>1 else '--help'
        解析器.add_argument(短旗标,长旗标,action='store_true',dest='求助',help=自身.帮助说明)
        for 声明项 in 自身.选项声明:
            旗标=声明项.旗标
            部分=旗标.split()#如 --host <host>
            长旗=部分[0]
            属性=长旗.lstrip('-').replace('-','_')
            可重复='...' in 旗标
            吃值='<' in 旗标
            if 可重复:
                解析器.add_argument(长旗,action='append',default=None,dest=属性,help=声明项.说明)
            elif 吃值:
                解析器.add_argument(长旗,default=None,dest=属性,help=声明项.说明)
            else:
                解析器.add_argument(长旗,action='store_true',dest=属性,help=声明项.说明)
        for 声明项 in 自身.位置参数:
            规格=声明项.规格
            参数名=规格.strip('[]<>').replace('...','').strip() or 'args'
            if '...' in 规格:
                解析器.add_argument(参数名,nargs='*',default=[],help=声明项.说明)
            elif 规格.startswith('['):
                解析器.add_argument(参数名,nargs='?',default=None,help=声明项.说明)
            else:
                解析器.add_argument(参数名,help=声明项.说明)
        return 解析器

    def 解析参数(自身,参数:list|tuple,选项:dict|None=None):
        '解析用户参数；成功则跑 action；帮助则写出并退出。选项是 dict'
        #解析前冻结参数。argparse 的帮助和错误都通过 SystemExit 离开。
        来源=选项['from'] if 选项 is not None and 'from' in 选项 else None
        参数快照=list(参数)
        解析器=自身.构建解析器()
        try:
            命名空间,未知=解析器.parse_known_args(参数快照)
        except SystemExit as 退出:
            退出码值=退出.code if isinstance(退出.code,int) else 1
            if 自身.退出覆盖:
                raise 命令错误(str(退出),退出码值)
            raise

        #求助时写出帮助。退出覆盖把这次 SystemExit 改成命令错误。
        if getattr(命名空间,'求助',False):
            文本=解析器.format_help()+自身.帮助尾
            def 默认写入标准(块:str):
                '写标准输出'
                sys.stdout.write(块)
            写出=自身.标准输出写入 if 自身.标准输出写入 is not None else 默认写入标准
            写出(文本 if 文本.endswith('\n') else 文本+'\n')
            if 自身.退出覆盖:
                raise 命令错误('help',0)
            raise SystemExit(0)

        #用户来源遇到未知旗标就拒绝，再记下命中的选项和位置词。
        if len(未知)>0 and 来源=='user':
            自身.报告错误(自身.程序名+': unknown option '+repr(未知[0]))
        自身.解析出的选项={}
        for 声明项 in 自身.选项声明:
            旗标=声明项.旗标.split()[0]
            属性=旗标.lstrip('-').replace('-','_')
            参数值=getattr(命名空间,属性,None)
            驼峰=短横转驼峰(旗标.lstrip('-'))
            if 参数值 is not None:
                自身.解析出的选项[驼峰]=参数值
        自身.位置词=[]
        for 声明项 in 自身.位置参数:
            规格=声明项.规格
            参数名=规格.strip('[]<>').replace('...','').strip() or 'args'
            参数值=getattr(命名空间,参数名,None)
            if isinstance(参数值,list):
                自身.位置词=list(参数值)
            elif 参数值 is not None:
                自身.位置词=[参数值]

        #登记了动作才跑同步 action。
        if 自身.动作 is not None:
            自身.动作()

内部流={
    'stdin':sys.stdin,
    'stdout':sys.stdout,
    'stderr':sys.stderr,
}

class 应用就绪:
    '启动成功信号。失败或被外部中止的启动不会调用监听'
    def __init__(自身):
        自身._互斥锁=threading.Lock()
        自身._已提交=False
        自身._就绪监听=[]

    def 提交(自身):
        '启动成功后调用一次。之后再登记的监听会立刻执行'
        with 自身._互斥锁:
            if 自身._已提交:
                return
            自身._已提交=True
            待执行监听=tuple(自身._就绪监听)
            自身._就绪监听.clear()
        for 监听 in 待执行监听:
            监听()

    def onReady(自身,监听:可调用)->可调用:
        '登记监听。已经提交则马上调用。返回取消函数。方法名是 appReady 服务约定'
        with 自身._互斥锁:
            if 自身._已提交:
                马上执行=True
            else:
                自身._就绪监听.append(监听)
                马上执行=False
        if 马上执行:
            监听()
            def 空取消():
                return None
            return 空取消
        def 取消():
            with 自身._互斥锁:
                if 监听 in 自身._就绪监听:
                    自身._就绪监听.remove(监听)
        return 取消

def 提供命令行(上下文:上下文,宿主:dict):
    '在任何树入口挂载之前，于宿主上下文上提供命令行、退出与可选就绪信号。宿主是 dict'
    if 'args' not in 宿主 or 宿主['args'] is None:
        快照=tuple()
    else:
        快照=tuple(宿主['args'])
    def 获取参数()->tuple:
        '返回不可变参数列表'
        return 快照
    上下文.提供服务('cmdlineArgs',{'get':获取参数})
    上下文.提供服务('appExit',宿主['exit'])
    if 'ready' in 宿主 and 宿主['ready'] is not None:
        上下文.提供服务('appReady',宿主['ready'])

def 标准输入结束退出(上下文:上下文,标签:object):
    '确认启动器已提供退出与就绪。标签仍由调用方传入，标准输入对端关闭不请求退出'
    退出=上下文.获取服务('appExit',False)
    就绪=上下文.获取服务('appReady',False)
    if 退出 is None or 就绪 is None:
        raise 启动错误('stdio 应用：启动器必须在插件树挂载前提供 appExit 与 appReady')

def 有动作(程序:命令)->bool:
    '程序是否登记了成功解析后的 action'
    return 程序.动作 is not None and callable(程序.动作)

def 配置退出与输出(程序:命令):
    '把退出与输出接到内部流'
    def 写入标准(文本:str):
        '写标准输出'
        内部流['stdout'].write(文本)
    def 写入错误(文本:str):
        '写标准错误'
        内部流['stderr'].write(文本)
    程序.覆盖退出().配置输出({'writeOut':写入标准,'writeErr':写入错误})

def 是否命令错误(错误:object)->bool:
    '帮助和解析拒绝走进程退出，其余失败继续抛'
    return isinstance(错误,命令错误)

def 解析命令行(上下文:上下文,程序:命令):
    '用应用的命令程序解析启动器不可变的参数快照'
    参数=上下文.获取服务('cmdlineArgs',False)
    退出=上下文.获取服务('appExit',False)
    if 参数 is None or 退出 is None:
        raise 启动错误(程序.设置程序名()+': 启动器必须在插件树挂载前提供 ctx.cmdlineArgs 与 ctx.appExit')
    if not 有动作(程序):
        raise 启动错误(程序.设置程序名()+': 程序中没有任何命令声明 action；parseCmdline 在解析成功后跑被调用命令的 action，应用代码在那里发布服务')
    配置退出与输出(程序)
    try:
        程序.解析参数(参数['get'](),{'from':'user'})
    except Exception as 错误:
        if not 是否命令错误(错误):
            raise
        退出(错误.exitCode)
