'退出码角标的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='dsh-tool-exit-badge'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.badge{{ {样式({
    '弹性':'none','左外边距':f'8{像素}','间距':f'5{像素}',
})} }}

{前缀}.dot{{ {样式({
    '弹性':'none','宽度':f'4{像素}','高度':f'4{像素}',
    '边框圆角':'50%','角形状':'round',
    '背景':变量('dsw-alias-state-error-primary'),
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'dsh-tool-exit-badge',
}]
