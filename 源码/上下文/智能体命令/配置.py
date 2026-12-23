'工作区指令发现与渲染的配置归一化'
from __future__ import annotations
import os
from ...基础设施.通用工具 import 紧凑json编码
from ...基础设施.通用工具 import 相对正斜杠路径
from ...工具.主目录路径 import 展开家目录路径,解析主目录
from ...工具.值 import 解析数据类,字段,任意json
from ...依赖.schemastery import 字符串字段,数字字段,整数字段,列表字段
from .异常 import 智能体命令错误

默认项目根标记=('.git',)
默认指令文件候选=('AGENTS.md','CLAUDE.md')
默认本地指令文件候选=('AGENTS.local.md','CLAUDE.local.md')
默认单源字节=1048576#单个指令文件的默认 UTF-8 字节上限
保留路径段=('','.','..')#这些段不能当候选文件名
智能体配置目录名='.agents'#与别的智能体工具共用的配置根


@解析数据类(错误=智能体命令错误)
class 运行时配置记录:
    '发现指令文件用的家目录与候选名，加上渲染预算和单文件上限'
    家目录:str=字段()
    智能体家目录:str=字段()
    项目根标记:tuple[str,...]=字段()
    指令文件候选:tuple[str,...]=字段()
    本地指令文件候选:tuple[str,...]=字段()
    最大字节:任意json=字段()
    最大源字节:int=字段()

    @classmethod
    def 从原始(类,配置值:dict)->运行时配置记录:
        '解析默认值、进程家目录以及合法的同目录候选。行里未声明的字段不能改写进程家目录'
        根标记=配置值['projectRootMarkers'] if 'projectRootMarkers' in 配置值 else None
        单源=配置值['maxSourceBytes'] if 'maxSourceBytes' in 配置值 else None
        return 类(
            解析主目录(配置值['dshHome'] if 'dshHome' in 配置值 else None),
            类.解析智能体主目录(配置值['agentsHome'] if 'agentsHome' in 配置值 else None),
            默认项目根标记 if 根标记 is None else tuple(根标记),
            类.解析候选(配置值['instructionFileCandidates'] if 'instructionFileCandidates' in 配置值 else None,默认指令文件候选),
            类.解析候选(配置值['localInstructionFileCandidates'] if 'localInstructionFileCandidates' in 配置值 else None,默认本地指令文件候选),
            配置值['maxBytes'],
            默认单源字节 if 单源 is None else 单源,
        )

    @staticmethod
    def 解析候选(候选列表:object,回退:tuple)->tuple:
        '过滤空段、.、..以及含路径分隔符的名字'
        候选名来源=回退 if 候选列表 is None else 候选列表
        return tuple(
            候选名 for 候选名 in 候选名来源
            if 候选名 not in 保留路径段 and ('\\' not in 候选名) and ('/' not in 候选名)
        )

    @staticmethod
    def 解析智能体主目录(显式路径:object|None=None)->str:
        '显式路径优先，其次非空白 DSH_AGENTS_HOME，否则 ~/.agents'
        来自环境=os.environ.get('DSH_AGENTS_HOME')
        if 显式路径 is not None:
            选中=显式路径
        elif 来自环境 is not None and len(str(来自环境).strip())>0:
            选中=来自环境
        else:
            选中=os.path.join(os.path.expanduser('~'),智能体配置目录名)
        return os.path.abspath(展开家目录路径(选中))

    def 基线身份(自身,工作目录:str,项目根:str)->str:
        '标识一份基线的发现、优先级与预算语义。返回供恢复时兼容检查的稳定序列化身份'
        return 紧凑json编码({
            'projectRoot':相对正斜杠路径(项目根,工作目录),
            'projectRootMarkers':自身.项目根标记,
            'maxBytes':自身.最大字节,
            'maxSourceBytes':自身.最大源字节,
            'instructionFileCandidates':自身.指令文件候选,
            'localInstructionFileCandidates':自身.本地指令文件候选,
        })


配置={#行里未声明的字段不能改写进程家目录
    'projectRootMarkers':列表字段(字符串字段(),默认值=list(默认项目根标记)),
    'maxBytes':数字字段(可空=False),
    'maxSourceBytes':整数字段(最小=1,默认值=默认单源字节),
    'instructionFileCandidates':列表字段(字符串字段(),默认值=list(默认指令文件候选)),
    'localInstructionFileCandidates':列表字段(字符串字段(),默认值=list(默认本地指令文件候选)),
}

def 智能体主目录展示(绝对主目录:str)->str:
    '默认根标为 ~/.agents，其余标为 $DSH_AGENTS_HOME。不返回机器路径'
    默认=os.path.abspath(os.path.join(os.path.expanduser('~'),智能体配置目录名))
    return '~/.agents' if 绝对主目录==默认 else '$DSH_AGENTS_HOME'
