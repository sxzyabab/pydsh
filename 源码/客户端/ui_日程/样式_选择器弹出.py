'选择器弹出层的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='picker-popover'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.panel{{ {样式({
    '定位':'fixed','上':'auto','左':'auto','盒模型':'border-box',
    '层叠顺序':1100,'显示':'flex','边框':0,
    '边框圆角':f'16{像素}',
    '背景':变量('dsw-specific-menu'),
    '背景滤镜':变量('dsw-menu-backdrop-filter'),
    变量('dsw-elevation-stroke-color'):'var(--dsw-alias-border-l1)',
    '盒阴影':变量('dsw-elevation-prominent'),
    变量('dsh-scrollbar-thumb'):'var(--dsw-alias-scrollbar-bg-l2)',
    变量('dsh-scrollbar-thumb-hover'):'var(--dsw-alias-scrollbar-hover-l2)',
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'日程选择器弹出样式',
}]
