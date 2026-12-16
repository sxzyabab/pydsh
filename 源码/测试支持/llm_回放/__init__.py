'从配置或环境安装 LLM 回放。会话夹具解析在 会话夹具.py，脚本处理在 回放脚本.py'
import os
from . import 异常,会话夹具,回放脚本,回放实现
from .异常 import 回放错误
from .会话夹具 import 解析会话日志,解析会话头,准备会话快照夹具供比较
from .回放脚本 import 派生回放脚本,解析脚本条目,加载回放脚本,加载会话脚本
from .回放实现 import 安装LLM回放

__all__=[
    'LLM回放插件','解析会话日志','解析会话头','派生回放脚本',
    '解析脚本条目','加载回放脚本','加载会话脚本','安装LLM回放',
    '准备会话快照夹具供比较',
]

class LLM回放插件:
    '从配置或环境安装回放'
    依赖=['llm']

    def __init__(自身,上下文,配置值=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        配置=自身.配置值
        if 配置 is None:
            配置={}
        文件=配置.get('file') or os.environ.get('DSH_SNAPSHOT_FILE')
        if 文件 is None or 文件=='':
            raise 回放错误('llm-replay: 需要夹具路径（Config.file 或 $DSH_SNAPSHOT_FILE）')
        回放实现.校验已配置模型(配置.get('providers'))
        覆盖=配置.get('overrideFile') or os.environ.get('DSH_SNAPSHOT_OVERRIDE')
        子环境=os.environ.get('DSH_SNAPSHOT_CHILD_FILES')
        if 'childFiles' not in 配置:
            子文件=子环境.split(os.pathsep) if 子环境 else []
        else:
            子文件=配置['childFiles']
        回放配置={'file':文件}
        if 覆盖:
            回放配置['overrideFile']=覆盖
        if 子文件:
            回放配置['childFiles']=子文件
        if 配置.get('providers') is not None:
            回放配置['providers']=配置['providers']
        if 配置.get('paceMs') is not None:
            回放配置['paceMs']=配置['paceMs']
        安装LLM回放(上下文,回放配置)

default=LLM回放插件
