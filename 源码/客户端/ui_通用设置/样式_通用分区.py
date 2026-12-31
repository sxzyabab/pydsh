'通用分区的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式

__all__=['样式模块','所有样式']

样式模块='generalSection'
前缀=f'[data-dsh-css="{样式模块}"]'

#功能贡献行自管铬与分隔；分区在列末剥掉末行分隔
样式文本=f'''
{前缀}.section{{ {样式({
    '显示':'flex','弹性方向':'column','宽度':'100%',
})} }}

{前缀}.section > [data-slot='settings.general.item'] > :last-child{{ {样式({
    '下边框':'none',
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'通用分区样式',
}]
