'设置表单的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='settings-form'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.form{{ {样式({
    '显示':'flex','弹性方向':'column',
})} }}

{前缀}.readOnly,{前缀}.unavailable{{ {样式({
    '外边距':f'0 0 12{像素}','字号':f'12{像素}','行高':1.5,
    '颜色':变量('dsw-alias-label-tertiary'),
})} }}

{前缀}.footer{{ {样式({
    '显示':'flex','交叉轴对齐':'center','间距':f'8{像素}',
    '上内边距':f'16{像素}',
})} }}

{前缀}.failed{{ {样式({
    '弹性':1,'最小宽度':0,'外边距':0,
    '字号':f'12{像素}','行高':1.5,
    '颜色':变量('dsw-alias-label-error'),
})} }}

{前缀}.discard{{ {样式({
    '外观':'none',
    '边框':f'1{像素} solid var(--dsw-alias-border-l3)',
    '边框圆角':变量('dsw-radius-md'),
    '内边距':f'5{像素} 14{像素}','字体':'inherit',
    '字号':f'13{像素}','行高':1.5,'光标':'pointer',
    '背景':'transparent','颜色':变量('dsw-alias-label-primary'),
})} }}

{前缀}.discard:disabled{{ {样式({
    '不透明度':0.4,'光标':'default',
})} }}

{前缀}.discard:focus-visible{{ {样式({
    '轮廓':'var(--dsw-focus-ring-width) solid var(--dsw-focus-ring-color, var(--dsw-alias-state-business-primary))',
    '轮廓偏移':f'1{像素}',
})} }}

{前缀}.save{{ {样式({
    '外观':'none',
    '边框':f'1{像素} solid transparent',
    '边框圆角':变量('dsw-radius-md'),
    '内边距':f'5{像素} 14{像素}','字体':'inherit',
    '字号':f'13{像素}','行高':1.5,'光标':'pointer',
    '背景':变量('dsw-alias-label-primary'),
    '颜色':变量('dsw-alias-bg-layer-3'),
})} }}

{前缀}.save:disabled{{ {样式({
    '不透明度':0.4,'光标':'default',
})} }}

{前缀}.save:focus-visible{{ {样式({
    '轮廓':'var(--dsw-focus-ring-width) solid var(--dsw-focus-ring-color, var(--dsw-alias-state-business-primary))',
    '轮廓偏移':f'1{像素}',
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'设置表单样式',
}]
