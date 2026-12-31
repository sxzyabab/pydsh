'缩放控件的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素,毫秒

__all__=['样式模块','所有样式']

样式模块='zoom-controls'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.panel{{ {样式({
    '定位':'absolute','层叠顺序':2,'行起始内嵌':'50%','下':f'14{像素}',
    '显示':'flex','交叉轴对齐':'center','间距':f'2{像素}','盒模型':'border-box',
    '内边距':f'4{像素} 6{像素}',
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l3)',
    '边框圆角':变量('dsw-radius-lg'),
    '颜色':变量('dsw-alias-label-primary'),
    '背景':变量('dsw-alias-bg-layer-1'),
    '盒阴影':变量('dsw-elevation-prominent'),
    '字号':f'12{像素}','行高':f'18{像素}',
    '不透明度':0,'指针事件':'none',
    '变换':f'translate(-50%, 16{像素}) scale(0.98)',
    '过渡':f'opacity 160{毫秒} ease-in, transform 160{毫秒} cubic-bezier(0.4, 0, 1, 1)',
    '将改变':'opacity, transform',
})} }}

{前缀}.visible{{ {样式({
    '不透明度':1,'指针事件':'auto',
    '变换':'translate(-50%, 0) scale(1)',
    '过渡':f'opacity 140{毫秒} ease-out, transform 180{毫秒} cubic-bezier(0.22, 1, 0.36, 1)',
})} }}

{前缀}.controlAnchor{{ {样式({'显示':'flex'})} }}

{前缀}.zoomButton{{ {样式({
    '宽度':f'28{像素}','内边距':0,'弹性':'none',
})} }}

{前缀}.percent{{ {样式({
    '显示':'inline-flex','交叉轴对齐':'center','主轴对齐':'center',
    '间距':f'2{像素}','最小宽度':f'58{像素}','行向内边距':f'6{像素}',
    '数字变体':'tabular-nums',
})} }}

{前缀}.zoomMenu{{ {样式({'最小宽度':f'112{像素}'})} }}

@media (hover: none), (pointer: coarse){{
    {前缀}.panel{{ {样式({
        '不透明度':1,'指针事件':'auto',
        '变换':'translate(-50%, 0) scale(1)',
    })} }}
}}

@media (prefers-reduced-motion: reduce){{
    {前缀}.panel,{前缀}.visible{{ {样式({
        '过渡时长':f'0.01{毫秒}',
    })} }}
}}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'缩放控件样式',
}]
