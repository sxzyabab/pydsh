'本页常量与样式表'
lazy import re
lazy from ..ui_基础界面组件 import (
    插件画稿子智能体,
    插件画稿搜索,
    插件画稿循环,
    插件画稿终端,
    插件画稿默认,
)
lazy from .样式_插件装载页 import 样式模块,所有样式
lazy from ...工具.官方组合包 import (
    隐藏组合包 as 内置档组合包,
    扩展组合包 as 始终展示,
    更多组合包 as 更多包,
)#组合包名的唯一定义处在 工具.官方组合包

__all__=[
    '样式模块','所有样式','高亮毫秒','行筛选阈值','卡片画稿尺寸','行画稿尺寸','安装终端行数',
    '已安装页','内置档组合包','始终展示','更多包','预览文件','条目画稿类','阶段点','短名前缀',
]

高亮毫秒=2400
行筛选阈值=10
卡片画稿尺寸=36
行画稿尺寸=30
安装终端行数=12
已安装页='installed'
预览文件=frozendict({
    '@deepseek-ai/dsh-experimental-badge-skill-bundle':'badge-skill-preview.zh.svg',
    '@deepseek-ai/dsh-experimental-voice-input-bundle':'voice-input-preview.zh.svg',
})
条目画稿类=frozendict({
    'shell':插件画稿终端,
    'agent-loop':插件画稿循环,
    'subagent':插件画稿子智能体,
    'web-search':插件画稿搜索,
})
阶段点=frozendict({'pending':'idle','loading':'ongoing','active':'done','failed':'error','unloading':'ongoing'})
短名前缀=re.compile(r'^dsh-(?:host-|client-)?')
