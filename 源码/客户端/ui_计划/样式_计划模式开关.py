'计划模式开关的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='plan-chip'
前缀=f'[data-dsh-css="{样式模块}"]'

#计划状态与同排模式控件共用紧凑几何
样式文本=f'''
{前缀}.wrap{{ {样式({
    '显示':'inline-flex','交叉轴对齐':'center','间距':f'6{像素}',
})} }}

{前缀}.chip{{ {样式({
    '显示':'inline-flex','交叉轴对齐':'center','间距':f'4{像素}',
    '高度':f'28{像素}','最小宽度':f'34{像素}','内边距':f'0 8{像素}',
    '边框':'none','边框圆角':变量('dsw-radius-sm'),
    '背景':变量('dsw-alias-state-business-tertiary'),
    '颜色':变量('dsw-alias-state-business-primary'),
    '字号':f'13{像素}','字重':500,'行高':f'20{像素}',
    '光标':'pointer',
})} }}

{前缀}.chip:hover:not(:disabled){{ {样式({
    '背景':'color-mix(in srgb, var(--dsw-alias-state-business-tertiary), var(--dsw-alias-state-business-primary) 6%)',
})} }}

{前缀}.chip:focus-visible{{ {样式({
    '轮廓':'var(--dsw-focus-ring-width) solid var(--dsw-focus-ring-color, var(--dsw-alias-state-business-primary))',
    '轮廓偏移':f'2{像素}',
})} }}

{前缀}.chip:disabled{{ {样式({
    '不透明度':0.6,'光标':'default',
})} }}

/* 标签前一个 14px 字形槽：静止时计划图标，悬停或键盘聚焦时换成圈叉表示将关掉计划模式 */
{前缀}.glyph{{ {样式({
    '显示':'inline-flex','弹性':'0 0 auto',
    '宽度':f'14{像素}','高度':f'14{像素}','颜色':'currentColor',
})} }}

{前缀}.hoverGlyph,{前缀}.chip:hover:not(:disabled) .restGlyph,{前缀}.chip:focus-visible .restGlyph{{ {样式({
    '显示':'none',
})} }}

{前缀}.chip:hover:not(:disabled) .hoverGlyph,{前缀}.chip:focus-visible .hoverGlyph{{ {样式({
    '显示':'block',
})} }}

{前缀}.error{{ {样式({
    '颜色':变量('dsw-alias-state-error-primary'),
    '字号':f'12{像素}','行高':f'18{像素}',
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'dsh-plan-chip',
}]
