'代码托管面板的宿主配置：Git 命令、各处时限与差异上限'
from __future__ import annotations
lazy from pydantic import BaseModel,ConfigDict,Field,field_validator
lazy from ....工具.超时 import 定时器延迟上限毫秒
lazy from .类型 import 判断分支前缀合法,默认配置

__all__=['面板配置']


class 面板配置(BaseModel):
    '代码托管面板的部署配置。缺席的键取默认值，未知键拒绝'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    git命令:str=Field(默认配置['gitCommand'],alias='gitCommand',min_length=1,description='git 可执行名或路径')
    git超时毫秒:int=Field(默认配置['gitTimeoutMs'],alias='gitTimeoutMs',gt=0,le=定时器延迟上限毫秒,description='一条 Git 命令的墙钟上限')
    宽限毫秒:int=Field(默认配置['graceMs'],alias='graceMs',gt=0,le=定时器延迟上限毫秒,description='关标准输入后留给进程的时间')
    输出字节上限:int=Field(默认配置['maxOutputBytes'],alias='maxOutputBytes',gt=0,le=定时器延迟上限毫秒,description='一条 Git 命令收集的标准输出上限')
    就绪超时毫秒:int=Field(默认配置['readinessTimeoutMs'],alias='readinessTimeoutMs',gt=0,le=定时器延迟上限毫秒,description='面板就绪的等待上限')
    分支上限:int=Field(默认配置['maxBranches'],alias='maxBranches',gt=0,description='列出的本地分支上限')
    工作树前缀:str=Field(默认配置['worktreePrefix'],alias='worktreePrefix',description='工作树分支名前缀')
    差异字节上限:int=Field(默认配置['maxDiffBytes'],alias='maxDiffBytes',gt=0,description='单个差异的字节上限')
    未跟踪文件上限:int=Field(默认配置['maxUntrackedFiles'],alias='maxUntrackedFiles',gt=0,description='未跟踪文件的上限')
    缓存差异字节上限:int=Field(默认配置['maxCachedDiffBytes'],alias='maxCachedDiffBytes',gt=0,description='补丁缓存的字节上限')

    @field_validator('git命令')
    @classmethod
    def 核对命令(类,待验:str)->str:
        '空白命令会在拉起时才失败'
        if len(待验.strip())==0:
            raise ValueError('gitCommand 不能为空')
        return 待验

    @field_validator('工作树前缀')
    @classmethod
    def 核对前缀(类,待验:str)->str:
        '前缀接上十六进制之后要仍是合法分支名'
        if not 判断分支前缀合法(待验):
            raise ValueError('worktreePrefix 必须能作为合法的 Git 分支名开头')
        return 待验

    def 转字典(自身)->dict:
        '内部 Git 辅助函数仍按线上键读配置'
        return 自身.model_dump(by_alias=True)
