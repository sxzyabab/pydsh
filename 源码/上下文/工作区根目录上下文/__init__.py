'把会话工作区根目录的直接子项作为可选的运行时上下文交给模型。每次组装时列举一层，不递归；运行时上下文投影按快照文本去重，所以内容不变时只在开场发送一次'
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
from ...基础设施.通用工具 import 紧凑json编码
from ...依赖.schemastery import 数字字段
from ...文件系统.文件系统 import 文件系统错误,解析选项
from . import 异常
from .异常 import 工作区根目录上下文错误
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['包名','工作区根目录上下文插件','工作区根目录上下文错误']

包名='@deepseek-ai/dsh-workspace-root-context'
上下文名='workspace-root:listing'#本包登记的运行时上下文名
默认最大条目=200#一次最多列出的直接子项数

配置={#插件装载器按这张 schemastery 字段表校验外部配置
    'maxEntries':数字字段(),
}

class 工作区根目录上下文插件:
    '登记工作区根目录列举上下文；列举失败时降级成提示文本，不阻断组装'
    依赖=['systemPrompt','workingDirectory','fs']#需要提示词注册表、当前目录与文件系统服务
    Config=配置

    def __init__(自身,上下文:上下文,配置值:dict|None=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值 if 配置值 is not None else {}

    def 初始化(自身):
        '校验配置并登记工作区根目录列举条目'
        上下文=自身.上下文
        最大条目=自身._取最大条目()

        def 生成文本(组装上下文:dict)->str:
            '没有智能体时不贡献文本；有智能体时列举它当前工作目录的直接子项'
            智能体=组装上下文['agent'] if 'agent' in 组装上下文 else None
            if 智能体 is None:
                return ''
            目录=上下文.workingDirectory.取当前目录(智能体.session)
            try:
                目标=上下文.fs.解析(目录,解析选项())
                条目列表=上下文.fs.列目录(目标)
            except 文件系统错误 as 错误:
                return '工作区根目录 '+紧凑json编码(目录)+' 的直接子项无法列举：'+str(错误)
            return 工作区根目录上下文插件.格式化(目录,条目列表,最大条目)

        #可选条目：抑制运行时上下文时会连同本项一起去掉；内容不变时投影不会重复发送
        上下文.systemPrompt.上下文({
            'name':上下文名,
            'order':上下文.systemPrompt.获取上下文顺序('WORKSPACE_ROOT_LISTING'),
            'interpolate':False,#目录名与条目按字面量
            'text':生成文本,
        })

    def _取最大条目(自身)->int:
        '读取 maxEntries。省略用默认值，非正整数直接失败'
        原始=自身.配置值['maxEntries'] if 'maxEntries' in 自身.配置值 else None
        if 原始 is None:
            return 默认最大条目
        if isinstance(原始,bool) or not isinstance(原始,int) or 原始<1:
            raise 工作区根目录上下文错误(
                'workspace-root-context：maxEntries 必须是正整数，实际得到 '+str(原始))
        return 原始

    @staticmethod
    def 格式化(目录:str,条目列表:list,最大条目:int)->str:
        '把直接子项排成 d/f 行；空目录与超限另行说明'
        标题='工作区根目录 '+紧凑json编码(目录)+' 的直接子项（不递归）：'
        if len(条目列表)==0:
            return 标题+'\n（空目录）'
        行列表=[]
        for 条目 in 条目列表[:最大条目]:
            标记={'directory':'d','file':'f'}[条目.类型] if 条目.类型 in ('directory','file') else '?'
            行列表.append(标记+'\t'+条目.名称)
        正文='\n'.join(行列表)
        if len(条目列表)>最大条目:
            正文+='\n…（共 '+str(len(条目列表))+' 项，仅列出前 '+str(最大条目)+' 项）'
        return 标题+'\n'+正文

default=工作区根目录上下文插件
