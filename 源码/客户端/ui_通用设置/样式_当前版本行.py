'当前版本行的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='currentVersion'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.row{{ {样式({
    '内边距':f'16{像素} 0',
    '颜色':变量('dsw-alias-label-primary'),
    '字号':f'14{像素}','行高':f'22{像素}',
    '溢出换行':'anywhere',
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'当前版本行样式',
}]
