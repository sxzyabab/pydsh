'命令文本的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量

__all__=['样式模块','所有样式']

样式模块='command'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.text{{ {样式({
    '显示':'block','最小宽度':'0','水平溢出':'auto',
    '空白':'var(--dsl-command-whitespace, pre)',
    '溢出换行':'anywhere',
    '颜色':变量('dsw-alias-label-primary'),
    变量('dsl-command-whitespace'):'var(--dsl-terminal-command-whitespace, pre)',
})} }}

{前缀}.text:focus-visible{{ {样式({
    '轮廓':'var(--dsw-focus-ring-width) solid var(--dsw-focus-ring-color, var(--dsw-alias-state-business-primary))',
    '轮廓偏移':'-2px',
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'命令文本样式',
}]
