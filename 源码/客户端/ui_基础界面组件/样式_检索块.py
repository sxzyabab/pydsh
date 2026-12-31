'检索块的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='search-block'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.检索块{{ {样式({
    '定位':'relative','外边距':f'16{像素} 0',
    '颜色':变量('dsw-alias-label-primary'),
    '背景':变量('dsw-alias-markdown-code-block'),
    '边框圆角':变量('dsw-radius-lg'),
    '显示':'flex','弹性方向':'column',
})} }}

{前缀}.检索块 .摘要{{ {样式({
    '弹性':1,'最小宽度':0,'溢出':'hidden',
    '文本溢出':'ellipsis','空白':'nowrap',
    '字体':变量('dsw-font-xs-13'),
    '颜色':变量('dsw-alias-label-secondary'),
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'检索块样式',
}]
