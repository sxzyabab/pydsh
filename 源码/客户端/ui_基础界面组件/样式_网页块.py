'网页块的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='web-block'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.网页块{{ {样式({
    '外边距':f'16{像素} 0','内边距':f'12{像素} 14{像素}',
    '颜色':变量('dsw-alias-label-primary'),
    '背景':变量('dsw-alias-markdown-code-block'),
    '边框圆角':变量('dsw-radius-lg'),
    '显示':'flex','弹性方向':'column',
})} }}

{前缀}.网页块 a{{ {样式({
    '颜色':变量('dsw-alias-link'),'字重':500,
    '文本装饰':'none',
})} }}

{前缀}.网页块 a:hover{{ {样式({
    '文本装饰':'underline dotted',
    '下划线偏移':f'3{像素}',
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'网页块样式',
}]
