'工作树开关的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='forge-worktree-toggle'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.root{{ {样式({
    '显示':'inline-flex','弹性':'none','交叉轴对齐':'center',
    '间距':f'2{像素}','最小宽度':0,
})} }}

{前缀}.toggle,
{前缀}.base,
{前缀}.current{{ {样式({
    '显示':'inline-flex','交叉轴对齐':'center','间距':f'6{像素}',
    '最小宽度':0,'高度':f'28{像素}','内边距':f'0 8{像素}',
    '边框':'none','边框圆角':变量('dsw-radius-sm'),'背景':'transparent',
    '颜色':变量('dsw-alias-label-secondary'),
    '字号':f'13{像素}','字重':500,'行高':f'20{像素}',
    '空白':'nowrap','光标':'pointer',
})} }}

@media (hover: hover){{
    {前缀}.toggle:hover:not([data-disabled]),
    {前缀}.base:hover:not(:disabled){{ {样式({
        '背景':变量('dsw-alias-interactive-bg-hover'),
    })} }}
}}

{前缀}.toggle[data-disabled]{{ {样式({
    '颜色':变量('dsw-alias-label-dimmed'),'光标':'default',
})} }}

{前缀}.base{{ {样式({
    '间距':f'4{像素}','最大宽度':f'200{像素}','右内边距':f'4{像素}',
})} }}

{前缀}.current{{ {样式({
    '盒模型':'content-box','最大宽度':f'200{像素}','字体族':'inherit',
})} }}

{前缀}.current svg{{ {样式({'弹性':'none'})} }}

{前缀}.base:focus-visible,
{前缀}.current:focus-visible,
{前缀}.toggle:has(.checkbox:focus-visible){{ {样式({
    '轮廓':'var(--dsw-focus-ring-width) solid var(--dsw-focus-ring-color, var(--dsw-alias-state-business-primary))',
    '轮廓偏移':f'2{像素}',
})} }}

{前缀}.base:disabled{{ {样式({'光标':'progress'})} }}

{前缀}.checkbox{{ {样式({
    '弹性':'none','宽度':f'14{像素}','高度':f'14{像素}','外边距':0,
    '强调色':变量('dsw-alias-brand-primary'),'光标':'inherit',
})} }}

{前缀}.checkbox:focus-visible{{ {样式({'轮廓':'none'})} }}

{前缀}.baseLabel{{ {样式({
    '最小宽度':0,'溢出':'hidden','文本溢出':'ellipsis',
})} }}

{前缀}.chevron{{ {样式({
    '弹性':'none','颜色':变量('dsw-alias-label-tertiary'),
    '过渡':'transform 120ms ease',
})} }}

{前缀}.chevronOpen{{ {样式({'变换':'rotate(180deg)'})} }}

{前缀}.option{{ {样式({
    '显示':'inline-flex','交叉轴对齐':'baseline','间距':f'8{像素}',
    '最小宽度':0,
})} }}

{前缀}.optionName{{ {样式({
    '最小宽度':0,'溢出':'hidden',
    '字体族':变量('ds-font-family-code'),'字号':f'12{像素}',
    '文本溢出':'ellipsis','空白':'nowrap',
})} }}

{前缀}.optionNote{{ {样式({
    '弹性':'none','颜色':变量('dsw-alias-label-tertiary'),
    '字号':f'12{像素}',
})} }}

@media (max-width: 600px){{
    {前缀}.root{{ {样式({
        '弹性方向':'column','交叉轴对齐':'flex-end','间距':0,
    })} }}

    {前缀}.base,
    {前缀}.current{{ {样式({'最大宽度':f'120{像素}'})} }}
}}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'工作树开关样式',
}]
