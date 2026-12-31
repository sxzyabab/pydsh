'''工作树界面取值：状态、基线、命名规则与错误。'''
from __future__ import annotations
lazy import re
lazy from dataclasses import dataclass as 数据类

__all__=['工作树界面状态','工作树界面错误','工作树基线','命名规则','检出原因']


class 工作树界面错误(Exception):
    '工作树界面操作被拒绝'
    def __init__(自身,码:str,消息:str):
        '记下机器可路由的码'
        super().__init__(消息)
        自身.code=码
        自身.name='WorktreeUiError'


@数据类(frozen=True)
class 工作树基线:
    '一条可选的基线分支'
    名称:str
    种类:str#current / remote-default / local / remote
    远程:str|None=None

    def 转字典(自身)->dict:
        '写成线协议字典'
        结果={'name':自身.名称,'kind':自身.种类}
        if 自身.远程 is not None:
            结果['remote']=自身.远程
        return 结果


@数据类(frozen=True)
class 工作树界面状态:
    '''一个会话的工作树状态。

    不可用原因是 not-git、read-only 或 outside-writable-root。'''
    目录:str|None
    源检出:str|None
    不可用原因:str|None=None
    分支:str|None=None
    基线:str|None=None
    等待中:bool=False
    创建中:bool=False
    已删除:bool=False
    失败原因:str|None=None

    def 转字典(自身)->dict:
        '写成线协议字典。缺席字段不写键'
        结果={}
        if 自身.目录 is not None:
            结果['directory']=自身.目录
        if 自身.源检出 is not None:
            结果['checkout']=自身.源检出
        if 自身.不可用原因 is not None:
            结果['unavailable']=自身.不可用原因
        if 自身.分支 is not None:
            结果['branch']=自身.分支
        if 自身.基线 is not None:
            结果['base']=自身.基线
        if 自身.等待中:
            结果['waiting']=True
        if 自身.创建中:
            结果['creating']=True
        if 自身.已删除:
            结果['missing']=True
        if 自身.失败原因 is not None:
            结果['failure']=自身.失败原因
        return 结果


class 命名规则:
    '对话框在输入名称时检查的分支名规则'

    _规则=re.compile(r'^(?!-)(?!.*\.\.)[A-Za-z0-9._/-]{1,244}$')

    @classmethod
    def 校验(类,名称:str):
        '不合法就抛错'
        if not isinstance(名称,str) or 类._规则.fullmatch(名称) is None:
            raise 工作树界面错误('worktreeUi/invalid-name','分支名不合法：'+repr(名称))
        if 名称.endswith('.lock') or 名称.endswith('/'):
            raise 工作树界面错误('worktreeUi/invalid-name','分支名不合法：'+repr(名称))
