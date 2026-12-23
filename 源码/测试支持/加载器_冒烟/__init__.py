'在这个进程里挂起一棵 Loader 树，看它能不能干净拆掉'
from __future__ import annotations
from collections.abc import Callable as 可调用
from typing import TYPE_CHECKING as 仅类型检查
import os,sys,io,tempfile,shutil
from ...启动.app启动 import 启动
from ...启动.app启动 import 启动错误
from .智能体轮次 import 驱动夹具轮次
from .异常 import 冒烟错误
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=[
    '驱动夹具轮次','加载器冒烟测试超时毫秒','清代理环境',
    '运行加载器冒烟','加载器_冒烟插件',
]

代理环境名=(
    'http_proxy','HTTP_PROXY','https_proxy','HTTPS_PROXY',
    'no_proxy','NO_PROXY','all_proxy','ALL_PROXY',
)
默认进程超时毫秒=30_000
加载器冒烟测试超时毫秒=默认进程超时毫秒+15_000

def 清代理环境()->dict:
    '返回把代理环境名清掉的覆盖表'
    return {名:None for 名 in 代理环境名}

def 运行加载器冒烟(选项:dict)->dict:
    '在隔离目录里挂起一棵插件树，然后拆掉。不再另起 Node'
    #进树前记下临时目录、旧环境和标准流，拆完才能放回
    父目录=选项.get('tempDirParent') or tempfile.gettempdir()
    工作目录=tempfile.mkdtemp(prefix=选项['tempDirPrefix'],dir=父目录)
    配置=os.path.abspath(选项['configPath'])
    旧目录=os.getcwd()
    要还原=('PYDSH_HOME','DSH_AGENTS_HOME')
    旧环境={键:os.environ.get(键) for 键 in 要还原}
    for 键 in (选项.get('env') or {}):
        if 键 not in 旧环境:
            旧环境[键]=os.environ.get(键)
    标准出=io.StringIO()
    标准错=io.StringIO()
    旧出,旧错=sys.stdout,sys.stderr
    期望=选项.get('expectedExitCode',0)
    try:
        #换上隔离环境后挂起插件树，再按期望退出码收口
        准备=选项.get('prepare')
        if 准备 is not None:
            准备(工作目录)
        os.environ['PYDSH_HOME']=os.path.join(工作目录,'.pydsh')
        os.environ['DSH_AGENTS_HOME']=os.path.join(工作目录,'.agents')
        for 键,值 in (选项.get('env') or {}).items():
            if 值 is None:
                os.environ.pop(键,None)
            else:
                os.environ[键]=值
        os.chdir(工作目录)
        sys.stdout=标准出
        sys.stderr=标准错
        上下文=启动(选项['label'],配置)
        上下文.纤程.拆除()
        检查=选项.get('inspect')
        if 检查 is not None:
            检查(工作目录)
        if 期望!=0:
            raise 冒烟错误(f"{选项['label']} 插件树挂起来了，但期望退出码 {期望}")
        return {'stdout':标准出.getvalue(),'stderr':标准错.getvalue()}
    except 冒烟错误:
        raise
    except Exception as 错误:
        #期望非零时把启动失败收成标准流，否则包成冒烟错误
        if 期望!=0:
            return {'stdout':标准出.getvalue(),'stderr':标准错.getvalue() or str(错误)}
        raise 冒烟错误(f"{选项['label']} 没有把插件树挂起来。{错误}") from 错误
    finally:
        #成败都还原标准流、目录和环境，并删掉临时目录
        sys.stdout=旧出
        sys.stderr=旧错
        os.chdir(旧目录)
        for 键,值 in 旧环境.items():
            if 值 is None:
                os.environ.pop(键,None)
            else:
                os.environ[键]=值
        shutil.rmtree(工作目录,ignore_errors=True)

class 加载器_冒烟插件:
    '冒烟由调用方直接跑，不挂进插件树'
    依赖=[]

    def __init__(自身,上下文:上下文,配置值:object=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        '无挂载动作'

default=加载器_冒烟插件
