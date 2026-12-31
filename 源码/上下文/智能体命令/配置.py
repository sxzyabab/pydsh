'工作区指令发现与渲染的配置归一化'
from __future__ import annotations
lazy import os
lazy from pydantic import BaseModel,ConfigDict,Field,field_validator
lazy from ...基础设施.通用工具 import 紧凑json编码
lazy from ...基础设施.通用工具 import 相对正斜杠路径
lazy from ...工具.主目录路径 import 主目录路径工具
lazy from .异常 import 智能体命令错误

默认项目根标记=('.git',)
默认指令文件候选=('AGENTS.md','CLAUDE.md')
默认本地指令文件候选=('AGENTS.local.md','CLAUDE.local.md')
默认单源字节=1048576#单个指令文件的默认 UTF-8 字节上限
保留路径段=('','.','..')#这些段不能当候选文件名
智能体配置目录名='.agents'#与别的智能体工具共用的配置根


class 智能体命令配置(BaseModel):
    '指令发现与渲染的部署配置。maxBytes 必填，未知键拒绝'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    家目录:str|None=Field(None,alias='dshHome',description='Harness 用户数据根，省略按环境与默认值解析')
    智能体家目录:str|None=Field(None,alias='agentsHome',description='智能体配置根，省略按环境与默认值解析')
    项目根标记:tuple[str,...]=Field(默认项目根标记,alias='projectRootMarkers',description='识别项目根的标记')
    指令文件候选:tuple[str,...]=Field(默认指令文件候选,alias='instructionFileCandidates',description='指令文件名候选')
    本地指令文件候选:tuple[str,...]=Field(默认本地指令文件候选,alias='localInstructionFileCandidates',description='本地指令文件名候选')
    最大字节:float=Field(alias='maxBytes',description='渲染指令的总字节预算')
    最大源字节:int=Field(默认单源字节,alias='maxSourceBytes',ge=1,description='单个指令文件的字节上限')

    @field_validator('指令文件候选','本地指令文件候选')
    @classmethod
    def 核对候选(类,待验:tuple)->tuple:
        '过滤空段、.、..以及含路径分隔符的名字'
        return tuple(
            候选名 for 候选名 in 待验
            if 候选名 not in 保留路径段 and ('\\' not in 候选名) and ('/' not in 候选名)
        )


class 运行时配置记录:
    '发现指令文件用的家目录与候选名，加上渲染预算和单文件上限'
    def __init__(自身,配置值:智能体命令配置):
        '从已校验配置补齐家目录与候选'
        自身.家目录=主目录路径工具.解析主目录(配置值.家目录)
        自身.智能体家目录=自身.解析智能体主目录(配置值.智能体家目录)
        自身.项目根标记=配置值.项目根标记
        自身.指令文件候选=配置值.指令文件候选
        自身.本地指令文件候选=配置值.本地指令文件候选
        自身.最大字节=配置值.最大字节
        自身.最大源字节=配置值.最大源字节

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
        return os.path.abspath(主目录路径工具.展开家目录路径(选中))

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


def 智能体主目录展示(绝对主目录:str)->str:
    '默认根标为 ~/.agents，其余标为 $DSH_AGENTS_HOME。不返回机器路径'
    默认=os.path.abspath(os.path.join(os.path.expanduser('~'),智能体配置目录名))
    return '~/.agents' if 绝对主目录==默认 else '$DSH_AGENTS_HOME'
