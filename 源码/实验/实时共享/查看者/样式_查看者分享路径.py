'查看者分享路径页的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='viewer-share-path'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.unavailable{{ {样式({
    '外边距':0,'内边距':f'12{像素}',
    '颜色':变量('dsw-alias-label-tertiary'),
    '字号':'var(--dsh-content-font-size-secondary, 13px)',
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'查看者分享路径样式',
}]
