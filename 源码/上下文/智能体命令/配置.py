'工作区指令发现与渲染的配置归一化'
import os
from dataclasses import dataclass as 数据类
from ...基础设施.通用工具 import 紧凑json编码
from ...基础设施.通用工具 import 相对正斜杠路径
from ...工具.主目录路径 import 展开家目录路径,解析主目录

from ...依赖.schemastery import 字符串字段,数字字段,整数字段,列表字段
from .异常 import 智能体命令错误

__all__=['配置','解析配置','工作区基线身份','默认项目根标记','默认指令文件候选','默认本地指令文件候选','默认单源字节','智能体命令错误']

默认项目根标记=('.git',)
默认指令文件候选=('AGENTS.md','CLAUDE.md')
默认本地指令文件候选=('AGENTS.local.md','CLAUDE.local.md')
默认单源字节=1048576#单个指令文件的默认 UTF-8 字节上限
保留路径段=set(('','.','..'))#这些段不能当候选文件名

@数据类(frozen=True)
class 发现配置记录:
    '发现指令文件用的家目录、根标记和候选名'
    家目录:str
    智能体家目录:str
    项目根标记:object
    指令文件候选:list
    本地指令文件候选:list

@数据类(frozen=True)
class 运行时配置记录:
    '发现字段加上渲染预算和单文件上限'
    家目录:str
    智能体家目录:str
    项目根标记:object
    指令文件候选:list
    本地指令文件候选:list
    最大字节:object
    最大源字节:object

配置={#行里未声明的字段不能改写进程家目录
    'projectRootMarkers':列表字段(字符串字段(),默认值=list(默认项目根标记)),
    'maxBytes':数字字段(可空=False),
    'maxSourceBytes':整数字段(最小=1,默认值=默认单源字节),
    'instructionFileCandidates':列表字段(字符串字段(),默认值=list(默认指令文件候选)),
    'localInstructionFileCandidates':列表字段(字符串字段(),默认值=list(默认本地指令文件候选)),
}

def 工作区基线身份(配置值,工作目录,项目根):
    '标识一份基线的发现、优先级与预算语义。返回供恢复时兼容检查的稳定序列化身份'
    return 紧凑json编码({
        'projectRoot':相对正斜杠路径(项目根,工作目录),
        'projectRootMarkers':配置值.项目根标记,
        'maxBytes':配置值.最大字节,
        'maxSourceBytes':配置值.最大源字节,
        'instructionFileCandidates':配置值.指令文件候选,
        'localInstructionFileCandidates':配置值.本地指令文件候选,
    })

def 解析指令文件候选(候选列表,回退):
    '过滤空段、.、..以及含路径分隔符的名字'
    候选名来源=list(回退) if 候选列表 is None else 候选列表
    return [候选名 for 候选名 in 候选名来源 if 候选名 not in 保留路径段 and ('\\' not in 候选名) and ('/' not in 候选名)]

def 解析智能体主目录(显式路径=None):
    '显式路径优先，其次非空白 DSH_AGENTS_HOME，否则 ~/.agents'
    来自环境=os.environ.get('DSH_AGENTS_HOME')
    if 显式路径 is not None:
        选中=显式路径
    elif 来自环境 is not None and len(str(来自环境).strip())>0:
        选中=来自环境
    else:
        选中=os.path.join(os.path.expanduser('~'),'.agents')
    return os.path.abspath(展开家目录路径(选中))

def 智能体主目录展示(绝对主目录):
    '默认根标为 ~/.agents，其余标为 $DSH_AGENTS_HOME'
    默认=os.path.abspath(os.path.join(os.path.expanduser('~'),'.agents'))
    return '~/.agents' if 绝对主目录==默认 else '$DSH_AGENTS_HOME'#不返回机器路径

def 解析发现配置(配置值):
    '解析渲染指令内容之前所用的配置子集。返回归一化的家目录、根标记与指令候选'
    根标记=配置值['projectRootMarkers'] if 'projectRootMarkers' in 配置值 else None
    return 发现配置记录(
        解析主目录(配置值['dshHome'] if 'dshHome' in 配置值 else None),
        解析智能体主目录(配置值['agentsHome'] if 'agentsHome' in 配置值 else None),
        list(默认项目根标记) if 根标记 is None else 根标记,
        解析指令文件候选(配置值['instructionFileCandidates'] if 'instructionFileCandidates' in 配置值 else None,默认指令文件候选),
        解析指令文件候选(配置值['localInstructionFileCandidates'] if 'localInstructionFileCandidates' in 配置值 else None,默认本地指令文件候选),
    )

def 解析配置(配置值):
    '解析默认值、进程家目录以及合法的同目录候选。行里未声明的字段不能改写进程家目录'
    发现入={}#只转发发现控件，家目录仍走进程解析
    if 'projectRootMarkers' in 配置值 and 配置值['projectRootMarkers'] is not None:
        发现入['projectRootMarkers']=配置值['projectRootMarkers']
    if 'instructionFileCandidates' in 配置值 and 配置值['instructionFileCandidates'] is not None:
        发现入['instructionFileCandidates']=配置值['instructionFileCandidates']
    if 'localInstructionFileCandidates' in 配置值 and 配置值['localInstructionFileCandidates'] is not None:
        发现入['localInstructionFileCandidates']=配置值['localInstructionFileCandidates']
    发现=解析发现配置(发现入)
    单源=配置值['maxSourceBytes'] if 'maxSourceBytes' in 配置值 else None
    return 运行时配置记录(
        发现.家目录,
        发现.智能体家目录,
        发现.项目根标记,
        发现.指令文件候选,
        发现.本地指令文件候选,
        配置值['maxBytes'],
        默认单源字节 if 单源 is None else 单源,
    )
