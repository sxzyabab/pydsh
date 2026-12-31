'设备信息卡的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='device-info'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.group{{ {样式({
    '显示':'flex','弹性方向':'column','间距':f'6{像素}',
    '内边距':f'16{像素} 0',
})} }}

{前缀}.title{{ {样式({
    '字号':f'14{像素}','字重':400,'行高':f'22{像素}',
    '颜色':变量('dsw-alias-label-primary'),
})} }}

{前缀}.row{{ {样式({
    '显示':'flex','主轴对齐':'space-between','交叉轴对齐':'baseline',
    '间距':f'12{像素}','字号':f'13{像素}','行高':f'20{像素}',
    '颜色':变量('dsw-alias-label-secondary'),
})} }}

{前缀}.value{{ {样式({
    '颜色':变量('dsw-alias-label-primary'),
    '文本对齐':'right','断词':'break-word',
})} }}

{前缀}.divider{{ {样式({
    '高度':f'0.5{像素}','背景':变量('dsw-alias-border-l2'),
    '外边距':f'8{像素} 0',
})} }}

{前缀}.dev{{ {样式({
    '显示':'flex','弹性方向':'column','间距':f'2{像素}',
    '内边距':f'8{像素}',
    '边框圆角':变量('dsw-radius-sm'),
    '背景':变量('dsw-alias-bg-module-platform'),
})} }}

{前缀}.devTitle{{ {样式({
    '显示':'flex','交叉轴对齐':'center','间距':f'6{像素}',
    '字号':f'13{像素}','行高':f'20{像素}',
})} }}

{前缀}.label{{ {样式({
    '颜色':变量('dsw-alias-label-primary'),
})} }}

{前缀}.presence{{ {样式({
    '字号':f'12{像素}','颜色':变量('dsw-alias-label-tertiary'),
})} }}

{前缀}.presence[data-live="true"]{{ {样式({
    '颜色':变量('dsw-alias-label-secondary'),
})} }}

{前缀}.current{{ {样式({
    '字号':f'12{像素}','内边距':f'0 6{像素}',
    '边框圆角':变量('dsw-radius-sm'),
    '背景':变量('dsw-alias-interactive-bg-hover'),
    '颜色':变量('dsw-alias-label-tertiary'),
})} }}

{前缀}.devSub{{ {样式({
    '字号':f'12{像素}','行高':f'18{像素}',
    '颜色':变量('dsw-alias-label-tertiary'),
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'设备信息样式',
}]
