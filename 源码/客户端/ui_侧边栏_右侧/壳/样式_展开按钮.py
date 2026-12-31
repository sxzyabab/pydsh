'右侧展开按钮的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='sidebar-right-expand'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
/* Align with the shared compact Button used by the adjacent More action. */
{前缀}.button{{ {样式({
    '弹性':'none','宽度':f'28{像素}','内边距':0,
    '颜色':变量('dsw-alias-label-secondary'),
})} }}

{前缀}.button svg{{ {样式({
    '宽度':f'15{像素}','高度':f'15{像素}',
})} }}

/* The left sidebar's panel icon, mirrored: the divider moves to the right side. */
{前缀}.icon{{ {样式({
    '变换':'scaleX(-1)',
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'右侧展开按钮样式',
}]
