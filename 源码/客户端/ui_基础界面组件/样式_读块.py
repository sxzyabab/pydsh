'读块的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='read-block'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.读块{{ {样式({
    '外边距':f'16{像素} 0',
    '颜色':变量('dsw-alias-label-primary'),
    '背景':变量('dsw-alias-markdown-code-block'),
    '边框圆角':变量('dsw-radius-lg'),
    '字体':变量('dsw-font-markdown-code-block'),
    '溢出':'auto','显示':'flex','弹性方向':'column',
})} }}

{前缀}.读块 .行{{ {样式({
    '显示':'flex','最小高度':'1lh','空白':'pre',
})} }}

{前缀}.读块 .槽{{ {样式({
    '弹性':'none','右外边距':f'12{像素}','文本对齐':'right',
    '颜色':变量('dsw-alias-label-tertiary'),
    '用户选择':'none',
})} }}

{前缀}.读块 .正文{{ {样式({
    '空白':'pre',
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'读块样式',
}]
