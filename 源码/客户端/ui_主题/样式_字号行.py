'字号行的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='font-size'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.row{{ {样式({
    '显示':'flex','交叉轴对齐':'center','间距':f'8{像素}',
    '内边距':f'16{像素} 0',
    '下边框':f'0.5{像素} solid var(--dsw-alias-border-l2)',
})} }}

{前缀}.rowText{{ {样式({
    '弹性':'1','最小宽度':'0','显示':'flex','弹性方向':'column',
    '间距':f'4{像素}','右内边距':f'48{像素}',
})} }}

/* 窄栏里宽行的右留白会把标题挤到步进器旁边，收窄一些 */
@media (max-width: 767px){{
    :global(html:not([data-windows-titlebar]):not([data-platform='darwin'])) {前缀}.row:not({前缀}.stacked) {前缀}.rowText{{ {样式({
        '右内边距':f'16{像素}',
    })} }}
    {前缀}.stacked{{ {样式({
        '弹性方向':'column','交叉轴对齐':'stretch',
    })} }}
    {前缀}.stacked {前缀}.rowText{{ {样式({
        '弹性':'none','右内边距':0,
    })} }}
}}

{前缀}.title{{ {样式({
    '字号':f'14{像素}','字重':400,'行高':f'22{像素}',
    '颜色':变量('dsw-alias-label-primary'),
})} }}

{前缀}.desc{{ {样式({
    '字号':f'12{像素}','字重':400,'行高':f'18{像素}',
    '颜色':变量('dsw-alias-label-tertiary'),
})} }}

{前缀}.control{{ {样式({
    '显示':'inline-flex','交叉轴对齐':'center','间距':f'8{像素}',
})} }}

{前缀}.stepper{{ {样式({
    '定位':'relative','显示':'inline-flex','交叉轴对齐':'center','主轴对齐':'center',
    '最小宽度':f'72{像素}','高度':f'36{像素}',
    '边框圆角':变量('dsw-radius-md'),
    '背景':变量('dsw-alias-bg-module-platform'),
})} }}

{前缀}.value{{ {样式({
    '最小宽度':f'18{像素}','文本对齐':'center',
    '字号':f'14{像素}','行高':f'22{像素}',
    '数字变体':'tabular-nums',
    '颜色':变量('dsw-alias-label-primary'),
})} }}

{前缀}.unit{{ {样式({
    '字号':f'14{像素}','行高':f'22{像素}',
    '颜色':变量('dsw-alias-label-secondary'),
})} }}

{前缀}.arrows{{ {样式({
    '定位':'absolute','右':f'8{像素}',
    '显示':'flex','弹性方向':'column','间距':f'2{像素}',
    '不透明度':0,
})} }}

/* 用不透明度而不是 visibility 藏按钮：它们仍留在 Tab 顺序与无障碍树里，
   键盘聚焦本身就会触发显示 */
@media (hover: hover){{
    {前缀}.stepper:hover {前缀}.arrows{{ {样式({'不透明度':1})} }}
}}

{前缀}.stepper:focus-within {前缀}.arrows{{ {样式({'不透明度':1})} }}

/* 没有悬停能力的设备没有触发显示的机会，常驻 */
@media (hover: none){{
    {前缀}.arrows{{ {样式({'不透明度':1})} }}
}}

{前缀}.arrow{{ {样式({
    '显示':'inline-flex','交叉轴对齐':'center','主轴对齐':'center',
    '宽度':f'17{像素}','高度':f'12{像素}','内边距':0,'边框':'none',
    '边框圆角':变量('dsw-radius-xs'),
    '背景':'color-mix(in srgb, var(--dsw-alias-bg-layer-1) 75%, transparent)',
    '颜色':变量('dsw-alias-label-primary'),'光标':'pointer',
})} }}

@media (hover: hover){{
    {前缀}.arrow:hover:not(:disabled){{ {样式({
        '背景':变量('dsw-alias-bg-layer-1'),
    })} }}
}}

{前缀}.arrow:disabled{{ {样式({
    '颜色':变量('dsw-alias-label-caption'),'光标':'default',
})} }}

{前缀}.expander{{ {样式({
    '显示':'inline-flex','交叉轴对齐':'center','主轴对齐':'center',
    '宽度':f'24{像素}','高度':f'24{像素}','内边距':0,'边框':'none',
    '边框圆角':变量('dsw-radius-xs'),
    '背景':'transparent',
    '颜色':变量('dsw-alias-label-tertiary'),'光标':'pointer',
})} }}

@media (hover: hover){{
    {前缀}.expander:hover{{ {样式({
        '背景':变量('dsw-alias-interactive-bg-hover'),
    })} }}
}}

{前缀}.expander svg{{ {样式({
    '过渡':'transform var(--ds-transition-duration-fast) var(--ds-ease-in-out)',
})} }}

{前缀}.expander[aria-expanded='true'] svg{{ {样式({
    '变换':'rotate(180deg)',
})} }}

@media (prefers-reduced-motion: reduce){{
    {前缀}.expander svg{{ {样式({'过渡':'none'})} }}
}}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'字号行样式',
}]
