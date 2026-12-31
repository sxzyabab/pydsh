'状态点的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素,秒

__all__=['样式模块','所有样式']

样式模块='state-dot'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.状态点{{ {样式({
    '定位':'relative','显示':'inline-block','弹性':'none',
})} }}

{前缀}.状态点.点::after{{ {样式({
    '内容':"''",'定位':'absolute','内嵌':'20%',
    '边框圆角':'50%','角形状':'round','背景':'currentColor',
})} }}

{前缀}.状态点[data-state='done']{{ {样式({
    '颜色':变量('dsw-alias-state-success-primary'),
})} }}

{前缀}.状态点[data-state='warning']{{ {样式({
    '颜色':变量('dsw-alias-state-warn-primary'),
})} }}

{前缀}.状态点[data-state='error']{{ {样式({
    '颜色':变量('dsw-alias-state-error-primary'),
})} }}

{前缀}.状态点[data-state='idle']{{ {样式({
    '颜色':变量('dsw-alias-state-idle-primary'),
})} }}

{前缀}.状态点.转{{ {样式({
    '弹性':'none','颜色':变量('dsw-alias-label-tertiary'),
})} }}

{前缀}.状态点 {前缀}.转运动{{ {样式({
    '变换原点':'center',
    '动画':f'dsh-state-dot-spin 1.5{秒} linear infinite',
})} }}

{前缀}.状态点 {前缀}.转轨,{前缀}.状态点 {前缀}.转弧{{ {样式({
    '填充':'none','描边':'currentColor',
    '描边宽度':2,'描边线帽':'round',
})} }}

{前缀}.状态点 {前缀}.转轨{{ {样式({'不透明度':0.25})} }}

{前缀}.状态点 {前缀}.转弧{{ {样式({
    '描边虚线':'12 150',
    '动画':f'dsh-state-dot-dash 1.5{秒} ease-in-out infinite',
})} }}

@keyframes dsh-state-dot-spin{{
    to{{ {样式({'变换':'rotate(360deg)'})} }}
}}

@keyframes dsh-state-dot-dash{{
    0%{{ {样式({'描边虚线':'12 150','描边虚线偏移':0})} }}
    50%{{ {样式({'描边虚线':'24 150','描边虚线偏移':-6})} }}
    100%{{ {样式({'描边虚线':'12 150','描边虚线偏移':0})} }}
}}

@media (prefers-reduced-motion: reduce){{
    {前缀}.状态点 {前缀}.转运动,{前缀}.状态点 {前缀}.转弧{{ {样式({'动画':'none'})} }}
    {前缀}.状态点 {前缀}.转弧{{ {样式({
        '描边虚线':'18 150','描边虚线偏移':-3,
    })} }}
}}

{前缀}.状态点.步{{ {样式({
    '显示':'inline-flex','交叉轴对齐':'center','主轴对齐':'center',
    '盒模型':'border-box','边框圆角':'50%','角形状':'round',
    '边框':f'1.5{像素} solid var(--dsw-alias-label-tertiary)',
    '颜色':变量('dsw-alias-label-primary-foreground'),
})} }}

{前缀}.状态点.步[data-state='done']{{ {样式({
    '边框颜色':变量('dsw-alias-state-success-primary'),
    '背景':变量('dsw-alias-state-success-primary'),
})} }}

{前缀}.状态点.步[data-state='error']{{ {样式({
    '边框颜色':变量('dsw-alias-state-error-primary'),
    '背景':变量('dsw-alias-state-error-primary'),
})} }}

{前缀}.状态点.步[data-state='warning']{{ {样式({
    '边框颜色':变量('dsw-alias-state-warn-primary'),
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'状态点样式',
}]
