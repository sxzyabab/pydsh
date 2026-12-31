'面向模型的工具：经工作树服务创建并进入新的 Git 工作树'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查,Annotated
lazy from dataclasses import dataclass as 数据类
lazy from ...基础设施.通用工具 import 紧凑json编码
lazy from ...模型后端.llm import harness错误
lazy from ...内核.工具 import 线上键
lazy from ..工作树 import (
    工作树错误,工作树配置非法,工作树已存在,工作树命令失败,工作树输出过大,工作树已拆除,
)
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['工作树工具错误','工具_工作树插件']

#子类写在父类前面
_失败码表=(
    (工作树配置非法,'WORKTREE_INVALID_ARGUMENT'),
    (工作树已存在,'WORKTREE_ALREADY_EXISTS'),
    (工作树命令失败,'WORKTREE_COMMAND_FAILED'),
    (工作树输出过大,'WORKTREE_OUTPUT_TOO_LARGE'),
    (工作树已拆除,'WORKTREE_UNAVAILABLE'),
)


class 工作树工具错误(harness错误):
    '工作树失败在工具结果上的投影'
    def __init__(自身,消息:str,码:str,名字:str='WorktreeError'):
        '码和名字来自领域类型，或本层判定没有调用方'
        super().__init__(消息,码)
        自身.name=名字
        自身.message=消息#工具错误读取的说明


@数据类(frozen=True)
class 工作树出参:
    'create_worktree 的输出'
    路径:str
    分支:str
    基点提交:str
    仓库根:str

    def 转字典(自身)->dict:
        '写成线协议值'
        return {
            'path':自身.路径,
            'branch':自身.分支,
            'baseCommit':自身.基点提交,
            'repositoryRoot':自身.仓库根,
        }


class 工具_工作树插件:
    '登记 create_worktree。执行只调用工作树服务'
    依赖=['tools','worktrees']

    def __init__(自身,上下文:上下文,配置值:object=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        '启动时登记 create_worktree'
        上下文=自身.上下文

        def 渲染(_参数:object,结果值:工作树出参)->list:
            '把结果交给模型'
            return [{'type':'text','text':紧凑json编码(结果值.转字典())}]

        def 呈现调用(名称:str|None,起点:str|None)->dict:
            '通用调用卡片'
            原始={}
            if 名称 is not None:
                原始['name']=名称
            if 起点 is not None:
                原始['from']=起点
            return {'card':'generic','title':'create_worktree','rawInput':原始}#标题保持工具名

        @上下文.tools.登记(
            名称='worktree_create',
            描述='从本地提交、分支或标签创建新的 Git 分支和工作树，然后把这个会话的工作目录改到那里。'
                +'默认从 HEAD 开始并生成名称。未提交的文件留在原来的检出里。已有的名称会失败。'
                +'离开时用 working_directory 配合 cd；检出和分支会保留。',
            渲染=渲染,
            呈现调用=呈现调用,
        )
        def 创建工作树(
            名称:Annotated[str|None,线上键('name'),'新分支名，也用作检出目录名。省略则生成唯一名称。']=None,
            起点:Annotated[str|None,线上键('from'),'作为起点的本地提交、分支或标签。默认 HEAD；不会 fetch。']=None,
            *,
            执行,
        )->工作树出参:
            '交给 worktrees 服务创建并进入'
            智能体=执行.智能体
            if 智能体 is None:
                raise 工作树工具错误(
                    'create_worktree 需要调用方智能体',
                    'TOOL_CONTEXT_UNAVAILABLE','ToolContextUnavailableError',
                )
            原始={}
            if 名称 is not None:
                原始['name']=名称
            if 起点 is not None:
                原始['from']=起点
            try:
                结果=上下文.worktrees.创建(智能体,原始)
            except 工作树错误 as 错误:
                for 类型,码 in _失败码表:
                    if isinstance(错误,类型):
                        raise 工作树工具错误(str(错误),码) from 错误
                raise 错误
            字典=结果.转字典()
            return 工作树出参(字典['path'],字典['branch'],字典['baseCommit'],字典['repositoryRoot'])

        return 创建工作树


default=工具_工作树插件
