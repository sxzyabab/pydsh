'查看者状态条的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式

__all__=['样式模块','所有样式']

样式模块='viewer-status-banner'
前缀=f'[data-dsh-css="{样式模块}"]'

#系统色回退写在值里，客户端样式表没加载时也要能读
样式文本=f'''
{前缀}.banner{{ {样式({
    '边框':'0.5px solid var(--dsw-alias-border-l2, CanvasText)',
    '背景':'var(--dsw-alias-bg-layer-2, Canvas)',
    '颜色':'var(--dsw-alias-label-primary, CanvasText)',
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'查看者状态条样式',
}]
