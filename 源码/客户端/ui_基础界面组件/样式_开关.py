'开关的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素,毫秒

__all__=['样式模块','所有样式']

样式模块='switch'
前缀=f'[data-dsh-css="{样式模块}"]'

#开合外观跟 aria-checked，胶囊轨道与圆形拇指退出全局超椭圆
样式文本=f'''
{前缀}.switch{{ {样式({
    '盒模型':'border-box','定位':'relative','弹性':'0 0 auto',
    '宽度':f'36{像素}','高度':f'20{像素}','内边距':f'2{像素}',
    '边框':0,'边框圆角':f'999{像素}','角形状':'round',
    '背景':变量('dsw-alias-border-l3'),'光标':'pointer',
})} }}

{前缀}.switch[aria-checked='true']{{ {样式({
    '背景':变量('dsw-alias-brand-primary'),
})} }}

{前缀}.switch:disabled{{ {样式({
    '光标':'default','不透明度':0.5,
})} }}

{前缀}.switch:focus-visible{{ {样式({
    '轮廓':'var(--dsw-focus-ring-width) solid var(--dsw-focus-ring-color, var(--dsw-alias-state-business-primary))',
    '轮廓偏移':f'2{像素}',
})} }}

{前缀}.thumb{{ {样式({
    '显示':'block','宽度':f'16{像素}','高度':f'16{像素}',
    '边框圆角':'50%','角形状':'round',
    '背景':变量('dsw-alias-label-primary-foreground'),
    '过渡':f'transform 120{毫秒} ease',
})} }}

{前缀}.switch[aria-checked='false'] {前缀}.thumb{{ {样式({
    '背景':变量('dsw-alias-switch-thumb'),
})} }}

{前缀}.switch[aria-checked='true'] {前缀}.thumb{{ {样式({
    '变换':f'translateX(16{像素})',
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'开关样式',
}]
