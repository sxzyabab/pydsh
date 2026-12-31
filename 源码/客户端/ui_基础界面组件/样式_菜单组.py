'菜单组的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='menu-group'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.group{{ {样式({'定位':'relative'})} }}

{前缀}.start{{ {样式({
    '定位':'absolute','上':0,'左':0,
    '宽度':f'1{像素}','高度':f'1{像素}',
    '不透明度':0,'指针事件':'none',
})} }}

{前缀}.group + {前缀}.group{{ {样式({'上外边距':f'3{像素}'})} }}

{前缀}.heading{{ {样式({
    '定位':'sticky','上':0,'层叠顺序':1,
    '内边距':f'4{像素} 7{像素} 2{像素}',
    '背景':'transparent','颜色':变量('dsw-alias-label-tertiary'),
    '字号':f'11{像素}','行高':f'16{像素}','字重':500,
})} }}

{前缀}.heading[data-stuck]{{ {样式({
    '背景':变量('dsw-alias-menu-group-header-fill'),
})} }}

:global(html:not([data-platform='darwin'])) {前缀}.heading{{ {样式({
    '边框圆角':变量('dsw-radius-md'),
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'菜单组样式',
}]
