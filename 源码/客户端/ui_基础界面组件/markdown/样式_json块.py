'json块的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='json-block'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.root{{ {样式({'外边距':f'4{像素} 0'})} }}

{前缀}.toggle{{ {样式({
    '字号':f'12{像素}','行高':f'18{像素}',
    '颜色':变量('dsw-alias-label-secondary'),
    '内边距':f'2{像素} 6{像素}','边框':'none','背景':'transparent',
    '光标':'pointer','边框圆角':f'6{像素}',
})} }}

{前缀}.toggle:hover{{ {样式({
    '背景':变量('dsw-alias-interactive-bg-hover'),
})} }}

{前缀}.body{{ {样式({
    '外边距':f'4{像素} 0 0','内边距':f'8{像素}',
    '最大高度':f'200{像素}','溢出':'auto',
    '背景':变量('dsw-alias-markdown-code-block'),
    '边框':f'1{像素} solid var(--dsw-alias-border-l1)',
    '边框圆角':f'6{像素}',
    '字体族':变量('ds-font-family-code'),
    '字号':f'11{像素}','行高':f'16{像素}',
    '颜色':变量('dsw-alias-label-primary'),
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'json块样式',
}]
