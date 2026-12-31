'内联编辑器的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='inline-editor'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.editor{{ {样式({
    '盒模型':'border-box','弹性':'1 1 auto','最小宽度':0,
    '最小高度':f'28{像素}','最大高度':f'127{像素}',
    '外边距':0,'内边距':f'3{像素} 8{像素}',
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l4)',
    '边框圆角':变量('dsw-radius-sm'),'轮廓':'none',
    '背景':变量('dsw-alias-bg-base'),
    '颜色':变量('dsw-alias-label-primary'),
    '字体':变量('dsw-font-xs-13'),
    '字体族':'Inter, var(--dsw-font-family)',
    '垂直溢出':'auto','调整大小':'none',
})} }}

{前缀}.editor:focus{{ {样式({
    '边框颜色':变量('dsw-alias-state-business-primary'),
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'内联编辑器样式',
}]
