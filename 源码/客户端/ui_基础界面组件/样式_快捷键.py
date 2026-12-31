'快捷键的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='shortcut'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.keys{{ {样式({
    '显示':'inline-flex','弹性':'none','交叉轴对齐':'center',
    '间距':f'3{像素}','颜色':变量('dsw-alias-label-tertiary'),
    '字号':f'12{像素}','行高':f'16{像素}','空白':'nowrap',
})} }}

{前缀}.key{{ {样式({
    '盒模型':'border-box','显示':'inline-flex',
    '交叉轴对齐':'center','主轴对齐':'center','字体':'inherit',
})} }}

{前缀}.tooltip{{ {样式({
    '颜色':'inherit','字号':f'11{像素}','行高':f'14{像素}','间距':f'2{像素}',
})} }}

{前缀}.tooltip {前缀}.key{{ {样式({
    '最小宽度':f'16{像素}','高度':f'16{像素}','内边距':f'0 2{像素}',
    '边框圆角':f'4{像素}','边框':0,
    '背景':变量('dsw-alias-tooltip-key-bg'),
})} }}

{前缀}.separator{{ {样式({'字体':'inherit'})} }}

{前缀}.joined{{ {样式({
    '盒模型':'border-box','高度':f'16{像素}','内边距':f'0 4{像素}',
    '边框圆角':f'4{像素}','背景':变量('dsw-alias-tooltip-key-bg'),
})} }}

{前缀}.joined {前缀}.key{{ {样式({
    '最小宽度':0,'高度':'auto','内边距':0,'边框':0,'背景':'transparent',
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'快捷键样式',
}]
