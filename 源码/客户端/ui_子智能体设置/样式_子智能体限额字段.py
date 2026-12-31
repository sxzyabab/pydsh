'子智能体限额字段的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='subagentLimits'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.helpText{{ {样式({'外边距':0})} }}

{前缀}.depthTable{{ {样式({
    '宽度':'100%','上外边距':f'8{像素}','下外边距':f'8{像素}',
    '边框合并':'collapse',
    '块向边框':f'0.5{像素} solid var(--dsw-alias-border-l2)',
    '字体':'inherit','文本对齐':'left',
})} }}

{前缀}.depthTable th,{前缀}.depthTable td{{ {样式({
    '内边距':f'6{像素} 0','垂直对齐':'top',
})} }}

{前缀}.depthTable th{{ {样式({
    '宽度':f'24{像素}','右内边距':f'8{像素}',
    '字重':500,'数字变体':'tabular-nums',
    '颜色':变量('dsw-alias-label-primary'),
})} }}

{前缀}.depthTable tr + tr{{ {样式({
    '上边框':f'0.5{像素} solid var(--dsw-alias-border-l2)',
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'子智能体限额节样式',
}]
