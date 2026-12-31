'插件详情区的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素,秒,视口高

__all__=['样式模块','所有样式']

样式模块='plugin-detail-section'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.section{{ {样式({
    '显示':'flex','弹性方向':'column','间距':f'12{像素}','最小宽度':0,
})} }}

{前缀}.document{{ {样式({
    '最小宽度':0,'最大高度':f'min(560{像素}, 60{视口高})',
    '垂直溢出':'auto','块向边框':f'0.5{像素} solid var(--dsw-alias-border-l1)',
    '滚动条槽':'stable','内边距':f'12{像素} 0','溢出换行':'anywhere',
})} }}

{前缀}.document:focus-visible{{ {样式({
    '轮廓':'var(--dsw-focus-ring-width) solid var(--dsw-focus-ring-color, var(--dsw-alias-state-business-primary))',
    '轮廓偏移':f'3{像素}',
})} }}

{前缀}.failure{{ {样式({
    '显示':'flex','交叉轴对齐':'center','间距':f'10{像素}',
})} }}

{前缀}.error{{ {样式({
    '显示':'inline-flex','交叉轴对齐':'center','间距':f'6{像素}',
    '外边距':0,'字号':f'13{像素}','行高':f'20{像素}',
    '颜色':变量('dsw-alias-state-error-primary'),
})} }}

{前缀}.skeleton{{ {样式({
    '显示':'flex','弹性方向':'column','间距':f'10{像素}',
})} }}

{前缀}.bar{{ {样式({
    '显示':'block','高度':f'12{像素}',
    '边框圆角':变量('dsw-radius-xs'),
    '背景':变量('dsw-alias-bg-skeleton'),
    '动画':f'{样式模块}-dsh-plugin-detail-skeleton 2{秒} cubic-bezier(0.36, 0, 0.64, 1) infinite',
})} }}

{前缀}.long{{ {样式({'宽度':f'min(480{像素}, 90%)'})} }}
{前缀}.short{{ {样式({'宽度':f'min(240{像素}, 50%)'})} }}

@keyframes {样式模块}-dsh-plugin-detail-skeleton{{
    0%{{ {样式({'不透明度':1})} }}
    40%{{ {样式({'不透明度':0.6})} }}
    80%, 100%{{ {样式({'不透明度':1})} }}
}}

@media (prefers-reduced-motion: reduce){{
    {前缀}.bar{{ {样式({'动画':'none'})} }}
}}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'插件详情区样式',
}]
