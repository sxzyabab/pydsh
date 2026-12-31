'超文本体的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='html-body'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.frame{{ {样式({
    '显示':'block','宽度':'100%','高度':'100%','最小高度':f'240{像素}',
    '边框':'none','背景':变量('dsw-alias-bg-base'),
})} }}

{前缀}.status{{ {样式({
    '外边距':0,'内边距':f'10{像素}',
    '颜色':变量('dsw-alias-label-secondary'),'空白':'normal',
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'超文本面板样式',
}]
