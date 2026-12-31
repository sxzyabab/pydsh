'''宿主侧共享的文件引用发现能力缝。文件引用是用户用 @ 点名的路径，服务按工作目录给出候选。

进程内的令牌与候选是 词法 里的两个 frozen 值对象；本模块只留能力缝本身与给模型看的固定提示。
提示文本是模型请求边界，一个字符都不改。
'''
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ...依赖.cordis import 服务
lazy from . import (词法,)
lazy from .词法 import 光标处活动令牌,文件提及工具,活动令牌,文件引用候选
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=[
    '包名','文件引用提示','文件引用服务',
    '光标处活动令牌','文件提及工具','活动令牌','文件引用候选',
]

包名='@deepseek-ai/dsh-file-reference'

文件引用提示=('以 @ 开头的记号是用户明确引用的路径。相对路径从工作区根解析；绝对路径标识宿主上的文件或目录。'
    +'末尾斜杠表示目录：当其内容重要时列出它。其余是文件：需要内容时使用 read 工具，并且在读取之前不要声称已经检查过。@"..." 用来引用含空格的路径。')

class 文件引用服务(服务):
    '宿主能力：为某智能体工作目录列举文件/目录候选'
    def __init__(自身,上下文:上下文):
        '登记为 ctx.fileReferences；抽象类不可直接实例化'
        if type(自身) is 文件引用服务:
            raise RuntimeError('@deepseek-ai/dsh-file-reference 是抽象文件引用服务；请加载本地实现（file-reference-local）')
        super().__init__(上下文,'fileReferences')

    def 列举候选(自身,智能体:object,查询:object,信号:object)->list:
        '子类实现：返回确定性的纯路径候选'
        raise NotImplementedError('未实现 FileReferenceService.list')

default=文件引用服务
