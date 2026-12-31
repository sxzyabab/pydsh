'头部前置控件的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='leading'
前缀=f'[data-dsh-css="{样式模块}"]'

#框只负责两个控件的排布；位置与拖拽留给壳的 leadingSeat
样式文本=f'''
/* The frame's leadingSeat (ui-layout AppFrame) owns placement — position,
   traffic-light clearance, no-drag; this box only lays out the two controls.
   Same 8px rhythm as the conversation header's trailing controls
   (ConversationRoot .headerUtilities/.headerCorner), so both ends of the
   title row read as one control set. */
{前缀}.controls{{ {样式({
    '显示':'flex','交叉轴对齐':'center','间距':f'8{像素}',
})} }}

{前缀}.iconButton{{ {样式({
    '弹性':'none','显示':'inline-flex','交叉轴对齐':'center','主轴对齐':'center',
    '宽度':f'28{像素}','高度':f'28{像素}','内边距':0,'边框':'none',
    '边框圆角':变量('dsw-radius-sm'),
    '背景':'transparent','颜色':变量('dsw-alias-label-secondary'),
    '光标':'pointer',
})} }}

{前缀}.iconButton:hover{{ {样式({
    '背景':变量('dsw-alias-interactive-bg-hover'),
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'头部前置控件样式',
}]
