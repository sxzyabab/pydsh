'配对申请的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='配对申请'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.section{{ {样式({
    '字号':f'13{像素}','行高':f'20{像素}',
})} }}

{前缀}.sourceIp,{前缀}.error{{ {样式({
    '外边距':0,
})} }}

{前缀}.label,{前缀}.sourceIp{{ {样式({
    '颜色':变量('dsw-alias-label-secondary'),
})} }}

{前缀}.error{{ {样式({
    '颜色':变量('dsw-alias-state-error-primary'),
})} }}

{前缀}.request{{ {样式({
    '显示':'flex','交叉轴对齐':'center','间距':f'12{像素}',
    '最小宽度':0,'内边距':f'12{像素}',
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l2)',
    '边框圆角':变量('dsw-radius-md'),
})} }}

{前缀}.details{{ {样式({
    '显示':'flex','弹性':1,'弹性方向':'column',
    '间距':f'8{像素}','最小宽度':0,
})} }}

{前缀}.identity{{ {样式({
    '显示':'flex','交叉轴对齐':'center','弹性换行':'wrap',
    '间距':f'8{像素}','最小宽度':0,
})} }}

{前缀}.code{{ {样式({
    '字体族':'var(--ds-font-family-code)',
    '字号':f'16{像素}','行高':f'24{像素}',
    '字间距':f'2{像素}','数字变体':'tabular-nums',
})} }}

{前缀}.sourceIp{{ {样式({
    '显示':'flex','弹性换行':'wrap','间距':f'4{像素} 8{像素}',
    '溢出换行':'anywhere',
})} }}

{前缀}.notice{{ {样式({
    '显示':'flex','弹性换行':'wrap','交叉轴对齐':'center',
    '间距':f'8{像素}',
})} }}

{前缀}.actions{{ {样式({
    '弹性':'none',
})} }}

{前缀}.empty{{ {样式({
    '显示':'flex','主轴对齐':'center','内边距':f'16{像素}',
})} }}

@container (max-width: 480px){{
    {前缀}.request{{ {样式({
        '弹性方向':'column','交叉轴对齐':'stretch',
    })} }}
}}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'配对申请样式',
}]
