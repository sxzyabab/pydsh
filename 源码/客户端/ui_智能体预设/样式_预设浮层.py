'预设浮层的几何。与 模态 同一套规则，但作用域键是本包的模块名，才能和帮助、查看器的变体规则对齐'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='agent-preset-overlay'
前缀=f'[data-dsh-css="{样式模块}"]'

#规则与 样式_模态 一一对应：整页层、单独上色的遮罩、次层上的对话框。
#作用域键不同，是为了让帮助页与查看器的变体类能挂在同一个 .dialog 上
样式文本=f'''
{前缀}.root{{ {样式({
    '指针事件':'auto',
    '定位':'fixed','内嵌':0,'层叠顺序':1000,
    '显示':'flex','交叉轴对齐':'center','主轴对齐':'center',
    '内边距':f'max(24{像素}, var(--dsh-frame-overlay-top, 24{像素})) 24{像素}',
})} }}

/* 只有上色部分避开原生标题栏 */
{前缀}.mask{{ {样式({
    '定位':'absolute','内嵌':'var(--dsh-frame-chrome-top, 0px) 0 0',
    '背景滤镜':变量('dsw-mask-blur'),
})} }}

{前缀}.mask::after{{ {样式({
    '内容':"''",'定位':'absolute','内嵌':0,
    '背景':变量('dsw-alias-bg-mask-1'),
    '动画':'presetOverlayEnter var(--ds-transition-duration) var(--ds-ease-in-out)',
})} }}

{前缀}.dialog{{ {样式({
    '盒模型':'border-box','定位':'relative','层叠顺序':1,
    '显示':'flex','弹性方向':'column','间距':f'20{像素}',
    '宽度':f'min(380{像素}, 100%)','内边距':f'0 0 24{像素}',
    '溢出':'hidden','边框':0,
    '边框圆角':变量('dsw-radius-panel'),
    '背景':变量('dsw-alias-bg-layer-2'),
    '盒阴影':变量('dsw-elevation-prominent'),
    '动画':'presetOverlayEnter var(--ds-transition-duration) var(--ds-ease-in-out)',
})} }}

@keyframes presetOverlayEnter{{
    from{{ {样式({'不透明度':0})} }}
    to{{ {样式({'不透明度':1})} }}
}}

@media (prefers-reduced-motion: reduce){{
    {前缀}.mask::after,{前缀}.dialog{{ {样式({'动画':'none'})} }}
}}

{前缀}.content{{ {样式({
    '显示':'flex','弹性方向':'column','宽度':'100%',
})} }}

{前缀}.header{{ {样式({
    '显示':'flex','交叉轴对齐':'center','主轴对齐':'space-between',
    '间距':f'8{像素}','内边距':f'22{像素} 24{像素} 12{像素}',
})} }}

{前缀}.title{{ {样式({
    '外边距':0,'字号':f'16{像素}','行高':f'24{像素}','字重':500,
    '颜色':变量('dsw-alias-label-primary'),
})} }}

{前缀}.close{{ {样式({
    '弹性':'none','显示':'inline-flex',
    '交叉轴对齐':'center','主轴对齐':'center',
    '宽度':f'28{像素}','高度':f'28{像素}','内边距':0,
    '边框':'none','边框圆角':变量('dsw-radius-sm'),
    '背景':'transparent','光标':'pointer',
    '颜色':变量('dsw-alias-label-secondary'),
})} }}

@media (hover: hover){{
    {前缀}.close:hover{{ {样式({
        '背景':变量('dsw-alias-interactive-bg-hover'),
    })} }}
}}

{前缀}.description{{ {样式({
    '外边距':0,'内边距':f'0 24{像素}',
    '字号':f'14{像素}','行高':f'22{像素}','字重':400,
    '颜色':变量('dsw-alias-label-primary'),
})} }}

{前缀}.body{{ {样式({
    '显示':'flex','弹性方向':'column','最小宽度':0,
    '上外边距':f'20{像素}','内边距':f'0 24{像素}',
})} }}

{前缀}.header + {前缀}.body{{ {样式({'上外边距':f'8{像素}'})} }}

{前缀}.footer{{ {样式({
    '显示':'flex','交叉轴对齐':'center','主轴对齐':'flex-end',
    '间距':f'8{像素}','内边距':f'0 24{像素}',
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'预设浮层几何',
}]
