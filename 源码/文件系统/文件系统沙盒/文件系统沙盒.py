'沙箱强制文件系统：变更前做策略围栏'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ..本地文件系统 import 本地文件系统,本地文件系统配置
lazy from ..文件系统 import 沙箱拒绝
lazy from ...沙盒.沙盒 import 沙盒根工具
lazy from .包含 import 包含判定工具
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...沙盒.沙盒策略 import 沙箱政策
    from ..文件系统 import (
        文件系统目标,仅新建意图,按版本替换意图,写结局,
        编辑请求,编辑守卫,编辑结局,
    )

__all__=['沙箱文件系统']

class 沙箱文件系统(本地文件系统):
    '写入前按沙盒策略围栏；默认模式经 sandboxMode 暴露。'
    依赖=['sandboxPolicy']
    Config=本地文件系统配置

    def __init__(自身,上下文:上下文,配置对象:本地文件系统配置):
        '模式与 workspace-write 回退根不在此保存，每次调用由沙盒策略解析。'
        super().__init__(上下文,配置对象)
        自身.默认模式=上下文.sandboxPolicy.默认模式

    @property
    def 沙箱模式(自身)->str:
        '部署默认模式，工具层读取以广告升级能力。'
        return 自身.默认模式

    def 写文本(自身,目标:文件系统目标,内容:str,期望:仅新建意图|按版本替换意图|None=None,沙箱政策:沙箱政策|None=None)->写结局:
        '点名本地文件系统而不用 super()：上下文壳下零参 super() 拿壳比类会抛类型错误。'
        return 本地文件系统.写文本(自身,自身.检查目标(目标,沙箱政策),内容,期望)

    def 编辑文本(自身,目标:文件系统目标,编辑:编辑请求,期望:编辑守卫|None=None,沙箱政策:沙箱政策|None=None)->编辑结局:
        return 本地文件系统.编辑文本(自身,自身.检查目标(目标,沙箱政策),编辑,期望)

    def 检查目标(自身,目标:文件系统目标,沙箱政策:沙箱政策|None=None)->文件系统目标:
        '按本次策略决定可写目标；拒绝时抛沙箱拒绝'
        政策=沙箱政策 if 沙箱政策 is not None else 自身.ctx.sandboxPolicy.解析()
        模式=政策.模式
        if 模式=='danger-full-access':
            return 目标
        展示路径=目标.展示路径
        if 模式=='read-only':
            raise 沙箱拒绝(f'不能写入「{展示路径}」：当前是只读模式')
        # workspace-write：对解析后的新鲜路径做包含判定，避免沿用已被替换的符号链接祖先。
        新鲜=自身.解析(展示路径)
        已包含=False
        for 根 in 沙盒根工具.可写根(政策):
            if 包含判定工具.是否路径位于下(新鲜.目标键,根):
                已包含=True
                break
        if 已包含 is False:
            raise 沙箱拒绝(f'不能写入「{展示路径}」：路径不在工作区可写范围内')
        return 新鲜

default=沙箱文件系统
