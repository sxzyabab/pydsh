'设置页分节的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='subagentCard'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.section{{ {样式({
    '最小宽度':'0','内边距':f'16{像素} 0',
})} }}

{前缀}.heading{{ {样式({
    '外边距':0,'字号':f'13{像素}','字重':600,'行高':1.5,
    '颜色':变量('dsw-alias-label-primary'),
})} }}

{前缀}.limitsSection{{ {样式({
    '显示':'grid',
    '网格列模板':'repeat(auto-fit, minmax(min(220px, 100%), 1fr))',
    '间距':f'16{像素}',
})} }}

{前缀}.limitsSection > {前缀}.heading{{ {样式({
    '网格列':'1 / -1',
})} }}

{前缀}.limitsSection > div input{{ {样式({
    '最小宽度':'0','数字变体':'tabular-nums',
})} }}

{前缀}.limitsSection > div[data-dsh-css] + div[data-dsh-css]{{ {样式({
    '上边框':'0',
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'子智能体卡片分节样式',
}]
