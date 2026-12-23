'新建 Git 分支与检出，再把调用会话的工作目录改到那里'
from __future__ import annotations
from collections.abc import Callable as 可调用
from typing import TYPE_CHECKING as 仅类型检查
import sys,threading,uuid
if 仅类型检查:
    from ...依赖.cordis import 上下文
from ...依赖.cordis import 服务
from ...基础设施.通用工具 import 是否整值数
from ...工具.超时 import 定时器延迟上限毫秒
from ...沙盒.沙盒策略 import 政策解析请求
from . import (
    类型,
    目录,
    进程,
)
from .类型 import (
    工作树错误,工作树配置非法,工作树已存在,工作树命令失败,工作树输出过大,工作树已拆除,
    创建请求字段,创建结果字段,是相对路径,创建结果,工作树配置,创建规格,
)
from .目录 import 准备目录脚本
from ...文件系统.文件系统 import 解析选项
from .进程 import 运行命令

默认目录='.agents/worktrees'#源仓库内的相对检出池
默认名称前缀='worktree-'
默认git命令='git'#Git 2.45 或更新的可执行名
默认python命令=sys.executable#沙箱内分配目录用的解释器
默认超时毫秒=60_000
默认宽限毫秒=3_000
默认输出字节=65_536
整数键=('timeoutMs','graceMs','maxOutputBytes')

def 读取配置(配置值:object,字段名:str,缺省:object)->object:
    '缺席用缺省；显式给出的值交给后面的校验'
    if not isinstance(配置值,dict) or 字段名 not in 配置值:
        return 缺省
    return 配置值[字段名]

def 要求正整数(字段名:str,数值:object)->int:
    '拒绝非整数和超过定时器上限的数'
    if not 是否整值数(数值) or 数值<=0 or 数值>定时器延迟上限毫秒:
        raise 工作树配置非法('工作树：'+字段名+' 必须是不超过 '+str(定时器延迟上限毫秒)+' 的正整数')
    return int(数值)

def 解析配置(配置值:object)->工作树配置:
    '补上缺省，并按服务构造时的规则拒绝非法配置'
    if 配置值 is None:
        配置值={}
    if not isinstance(配置值,dict):
        raise 工作树配置非法('工作树：配置必须是对象')
    目录=读取配置(配置值,'directory',默认目录)
    if not 是相对路径(目录):
        raise 工作树配置非法('工作树：directory 必须是不含点段的相对目录')
    名称前缀=读取配置(配置值,'namePrefix',默认名称前缀)
    if not isinstance(名称前缀,str) or 名称前缀.startswith('-') or not 是相对路径(名称前缀+'name'):
        raise 工作树配置非法('工作树：namePrefix 必须能生成相对分支名')
    命令表={}
    for 字段名,缺省 in (('gitCommand',默认git命令),('pythonCommand',默认python命令)):
        命令=读取配置(配置值,字段名,缺省)
        if not isinstance(命令,str) or len(命令.strip())==0:
            raise 工作树配置非法('工作树：'+字段名+' 不能为空')
        命令表[字段名]=命令#保留原文，只拒绝空白
    缺省整数={'timeoutMs':默认超时毫秒,'graceMs':默认宽限毫秒,'maxOutputBytes':默认输出字节}
    整数表={}
    for 字段名 in 整数键:
        整数表[字段名]=要求正整数(字段名,读取配置(配置值,字段名,缺省整数[字段名]))
    return 工作树配置(
        目录,名称前缀,命令表['gitCommand'],命令表['pythonCommand'],
        整数表['timeoutMs'],整数表['graceMs'],整数表['maxOutputBytes'],
    )

class 配置模式:
    '供纤程在启动前调用的配置校验'
    def 校验数据(自身,数据:object=None)->工作树配置:
        '缺省补齐并拒绝非法配置，返回完整配置'
        return 解析配置(数据)

class 工作树服务(服务):
    '在已挂载的文件系统与沙箱下创建保留的 Git 工作树，成功后才进入它'
    依赖=['workingDirectory','fs','subprocess','sandbox','sandboxPolicy']
    Config=配置模式()

    def __init__(自身,上下文:上下文,配置值:object=None):
        '校验配置，以 worktrees 登记，并在拆除时等到在途创建结束'
        super().__init__(上下文,'worktrees')
        自身.配置=解析配置(配置值)
        自身.上下文=上下文#服务查找走本插件上下文，不走没有这些依赖的调用方
        自身.拆除原因=None
        自身.锁=threading.Lock()
        自身.在途=set()
        def 寿命效果()->可调用:
            '拆除时记下原因并等到在途创建结束'
            def 拆除():
                '拒绝后来的创建，并等待每一笔在途创建'
                if 自身.拆除原因 is None:
                    自身.拆除原因=工作树已拆除('工作树服务已拆除')#后来的创建会看见这个原因
                with 自身.锁:#抄一份再等，避免边等边改集合
                    门列表=list(自身.在途)
                for 门 in 门列表:
                    门.wait()
            return 拆除
        上下文.副作用(寿命效果,'worktrees.lifetime()')

    def 创建(自身,智能体:object,请求:object=None)->创建结果:
        '在钉住的本地修订上新建分支与检出，然后进入它。已有分支或路径会失败'
        if 自身.拆除原因 is not None:
            raise 自身.拆除原因
        门=threading.Event()
        with 自身.锁:
            自身.在途.add(门)
        try:
            return 自身.创建检出(智能体,自身.解析请求(请求))
        finally:
            门.set()
            with 自身.锁:
                自身.在途.discard(门)

    def 解析请求(自身,请求:object)->创建规格:
        '缺省名称用前缀加 UUID，缺省修订用 HEAD'
        if 请求 is None:
            请求={}
        if not isinstance(请求,dict):
            raise 工作树配置非法('工作树请求必须是对象')
        if 'name' in 请求 and 请求['name'] is not None:
            分支=请求['name']
        else:
            分支=自身.配置.名称前缀+str(uuid.uuid4())
        if not isinstance(分支,str) or not 是相对路径(分支) or 分支.startswith('-'):
            raise 工作树配置非法('工作树名称必须是相对 Git 分支名')
        if 'from' in 请求 and 请求['from'] is not None:
            修订=请求['from']
        else:
            修订='HEAD'#不抓取
        if not isinstance(修订,str) or len(修订)==0:
            raise 工作树配置非法('工作树 from 必须是本地提交、分支或标签')
        return 创建规格(分支,修订)

    def 创建检出(自身,智能体:object,规格:创建规格)->创建结果:
        '解析源仓库、拒绝已有分支与路径，再在沙箱里分配目录并检出'
        #解析仓库根，拒绝已有分支和已有路径
        上下文=自身.上下文
        当前目录=上下文.workingDirectory.确保目录(智能体)#目录消失时回到原项目
        政策=上下文.sandboxPolicy.解析(政策解析请求(智能体.session))
        def 跑git(目录:str,参数:list,允许退出码:list|None=None,环境:dict|None=None)->命令结局:
            '带上关闭钩子与文件系统监视的 git 参数'
            return 运行命令(
                上下文,自身.配置,政策,目录,
                [自身.配置.git命令,'--no-lazy-fetch','-c','core.hooksPath=/dev/null','-c','core.fsmonitor=false']+list(参数),
                允许退出码,环境,
            )
        跑git(当前目录,['check-ref-format','refs/heads/'+规格.分支])
        根输出=跑git(当前目录,['rev-parse','--show-toplevel'])
        顶层=根输出.标准输出
        if 顶层.endswith('\r\n'):
            顶层=顶层[:-2]
        elif 顶层.endswith('\n'):
            顶层=顶层[:-1]
        根目标=上下文.fs.解析(顶层,解析选项(当前目录))
        仓库根=上下文.fs.进程路径(根目标)
        基线=跑git(仓库根,['rev-parse','--verify','--end-of-options',规格.修订+'^{commit}'])
        基线提交=基线.标准输出.strip()
        分支查询=跑git(仓库根,['show-ref','--verify','--quiet','refs/heads/'+规格.分支],[0,1])#退出码 0 表示分支已存在
        if 分支查询.退出码==0:
            raise 工作树已存在('工作树分支已存在：'+规格.分支)
        池目标=上下文.fs.解析(自身.配置.目录,解析选项(仓库根))
        池路径=上下文.fs.进程路径(池目标)
        目的目标=上下文.fs.解析(规格.分支,解析选项(池路径))
        路径=上下文.fs.进程路径(目的目标)
        if 上下文.fs.链接状态(路径,None) is not None:
            raise 工作树已存在('工作树路径已存在')

        #先登记工作树再检出，并关掉会跑外部程序的过滤器
        try:
            运行命令(
                上下文,自身.配置,政策,仓库根,
                [自身.配置.python命令,'-c',准备目录脚本,池路径,路径],
            )
            跑git(仓库根,['--work-tree',仓库根,'worktree','add','--no-checkout','-b',规格.分支,'--',路径,基线提交])
            过滤器查询=跑git(路径,['config','--null','--name-only','--get-regexp','^filter\\.'],[0,1])#没有匹配时退出码是 1
            驱动=set()
            for 配置键 in 过滤器查询.标准输出.split('\0'):#git --null 以空字节分隔
                分隔=配置键.rfind('.')
                if 分隔>len('filter.') and 配置键[分隔+1:] in ('clean','smudge','process','required'):#这四项会跑外部程序
                    驱动.add(配置键[len('filter.'):分隔])
            覆盖={'GIT_CONFIG_COUNT':str(len(驱动)*4)}#每个过滤器四条临时配置，不改仓库配置
            下标=0
            for 驱动名 in 驱动:
                for 属性 in ('clean','smudge','process','required'):
                    覆盖['GIT_CONFIG_KEY_'+str(下标)]='filter.'+驱动名+'.'+属性
                    覆盖['GIT_CONFIG_VALUE_'+str(下标)]='false' if 属性=='required' else ''#required 为假，其余清空
                    下标+=1
            跑git(路径,['--work-tree',路径,'reset','--hard','--no-recurse-submodules',基线提交],None,覆盖)
            规范路径=上下文.workingDirectory.切换目录(智能体,路径)
            return 创建结果(规范路径,规格.分支,基线提交,仓库根)
        except Exception as 错误:
            文本=str(错误)
            raise 工作树命令失败('未能完成工作树 '+规格.分支+'。已创建的检出和分支会保留。'+文本) from 错误

__all__=[
    '工作树服务','工作树错误','工作树配置非法','工作树已存在','工作树命令失败',
    '工作树输出过大','工作树已拆除','创建请求字段','创建结果字段','解析配置',
    '工作树配置','创建规格','创建结果','命令结局',
]#框架槽不入表

default=工作树服务#加载器把类当插件
