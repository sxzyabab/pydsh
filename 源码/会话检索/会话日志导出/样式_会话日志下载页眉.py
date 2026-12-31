'会话日志下载页眉的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='session-log-download'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀} .moreButton{{ {样式({
    '弹性':'none','宽度':f'28{像素}','内边距':0,
    '颜色':变量('dsw-alias-label-secondary'),
})} }}

{前缀} .moreButton svg{{ {样式({
    '宽度':f'15{像素}','高度':f'15{像素}',
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'会话日志导出页眉样式',
}]
