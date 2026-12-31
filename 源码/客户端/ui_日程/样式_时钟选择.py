'时钟选择的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='clock-picker'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.clock{{ {样式({
    '弹性方向':'row','间距':f'2{像素}','内边距':f'3{像素}',
})} }}

{前缀}.column{{ {样式({
    '显示':'flex','弹性方向':'column','宽度':f'52{像素}',
    '最大高度':f'216{像素}','垂直溢出':'auto','过度滚动行为':'contain',
})} }}

{前缀}.option{{ {样式({
    '显示':'flex','弹性':'none','交叉轴对齐':'center','主轴对齐':'center',
    '最小高度':f'32{像素}','边框圆角':f'10{像素}',
    '颜色':变量('dsw-alias-label-primary'),
    '字号':f'13{像素}','数字变体':'tabular-nums','行高':1.6,
    '光标':'pointer','轮廓':'none',
})} }}

{前缀}.option:hover{{ {样式({'背景':变量('dsw-alias-interactive-bg-hover')})} }}

{前缀}.option:focus-visible{{ {样式({
    '轮廓':'2px solid var(--dsw-focus-ring-color, var(--dsw-alias-state-business-primary))',
    '轮廓偏移':f'-2{像素}',
})} }}

{前缀}.selected{{ {样式({
    '颜色':变量('dsw-alias-label-primary'),
    '背景':变量('dsw-alias-button-ghost-active-fill'),
    '盒阴影':'inset 0 0 0 1px var(--dsw-alias-button-ghost-active-border)',
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'日程时钟选择样式',
}]
