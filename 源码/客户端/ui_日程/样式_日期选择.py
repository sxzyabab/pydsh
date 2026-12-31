'日期选择的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='date-picker'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.calendar{{ {样式({
    '弹性方向':'column','间距':f'4{像素}',
    '宽度':f'232{像素}','内边距':f'8{像素}',
})} }}

{前缀}.head{{ {样式({
    '显示':'flex','交叉轴对齐':'center','主轴对齐':'space-between','间距':f'4{像素}',
})} }}

{前缀}.title{{ {样式({
    '弹性':'1 1 auto','颜色':变量('dsw-alias-label-primary'),
    '字号':f'13{像素}','行高':1.6,'文本对齐':'center',
})} }}

{前缀}.nav{{ {样式({
    '显示':'inline-flex','弹性':'none','交叉轴对齐':'center','主轴对齐':'center',
    '宽度':f'26{像素}','高度':f'26{像素}','内边距':0,'边框':0,
    '边框圆角':f'8{像素}','背景':'transparent',
    '颜色':变量('dsw-alias-label-secondary'),'光标':'pointer',
})} }}

{前缀}.nav:hover{{ {样式({'背景':变量('dsw-alias-interactive-bg-hover')})} }}

{前缀}.nav:focus-visible{{ {样式({
    '轮廓':'2px solid var(--dsw-focus-ring-color, var(--dsw-alias-state-business-primary))',
    '轮廓偏移':f'-2{像素}',
})} }}

{前缀}.grid{{ {样式({
    '显示':'flex','弹性方向':'column','间距':f'2{像素}',
})} }}

{前缀}.week{{ {样式({
    '显示':'grid','网格列模板':'repeat(7, 1fr)','间距':f'2{像素}',
})} }}

{前缀}.weekday{{ {样式({
    '显示':'flex','交叉轴对齐':'center','主轴对齐':'center',
    '高度':f'22{像素}','颜色':变量('dsw-alias-label-tertiary'),
    '字号':f'11{像素}','行高':1.6,
})} }}

{前缀}.cell{{ {样式({
    '显示':'flex','交叉轴对齐':'center','主轴对齐':'center',
    '高度':f'28{像素}','边框圆角':f'8{像素}',
    '颜色':变量('dsw-alias-label-primary'),
    '字号':f'13{像素}','数字变体':'tabular-nums','行高':1.6,
    '光标':'pointer','轮廓':'none',
})} }}

{前缀}.cell:hover{{ {样式({'背景':变量('dsw-alias-interactive-bg-hover')})} }}

{前缀}.cell:focus-visible{{ {样式({
    '轮廓':'2px solid var(--dsw-focus-ring-color, var(--dsw-alias-state-business-primary))',
    '轮廓偏移':f'-2{像素}',
})} }}

{前缀}.cell[aria-current='date']{{ {样式({
    '盒阴影':'inset 0 0 0 0.5px var(--dsw-alias-border-l3)',
})} }}

{前缀}.selected{{ {样式({
    '颜色':变量('dsw-alias-label-primary'),
    '背景':变量('dsw-alias-button-ghost-active-fill'),
    '盒阴影':'inset 0 0 0 1px var(--dsw-alias-button-ghost-active-border)',
})} }}

{前缀}.blank{{ {样式({'高度':f'28{像素}'})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'日程日期选择样式',
}]
