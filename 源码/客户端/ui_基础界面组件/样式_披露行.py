'披露行的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素,毫秒

__all__=['样式模块','所有样式']

样式模块='disclosure'
前缀=f'[data-dsh-css="{样式模块}"]'

#共享披露头：[16px 前置] 间距 6 [标题]。
#字号与行高一律跟设置里的正文字号走：标题用次级字号（正文减一档，到 14 以下再减二），
#行高、前置盒与字形边缘按正文像素增量一起平移，图标才保持自己那份视觉占比
样式文本=f'''
{前缀}.root{{ {样式({
    '显示':'flex','弹性方向':'column','宽度':'100%','最小宽度':0,
})} }}

{前缀}.header{{ {样式({
    '显示':'flex','交叉轴对齐':'center','最小宽度':0,
})} }}

{前缀}.header[data-has-accessory]{{ {样式({'间距':f'8{像素}'})} }}

{前缀}.header[data-has-accessory] {前缀}.row{{ {样式({'弹性':'0 1 auto'})} }}

{前缀}.row{{ {样式({
    '弹性':f'1 1 auto','定位':'relative','溢出':'hidden','显示':'flex',
    '交叉轴对齐':'center',
    '高度':'calc(24px + var(--dsh-content-font-delta, 0px))',
    '最小宽度':0,
    '颜色':变量('dsw-alias-label-tertiary'),
    '过渡':f'color 100{毫秒} ease',
})} }}

{前缀}.row[data-expandable]{{ {样式({'光标':'pointer'})} }}

@media (hover: hover){{
    {前缀}.row:hover{{ {样式({'颜色':变量('dsw-alias-label-secondary')})} }}
}}

{前缀}.leading{{ {样式({
    '定位':'relative','弹性':'none',
    '宽度':'calc(16px + var(--dsh-content-font-delta, 0px))',
    '高度':'calc(16px + var(--dsh-content-font-delta, 0px))',
    '显示':'inline-flex','交叉轴对齐':'center','主轴对齐':'center',
    '右外边距':f'6{像素}','内边距':0,'边框':'none','背景':'none',
    '颜色':'inherit',
})} }}

/* 图标按 CSS 尺寸覆盖各 svg 自带的 width/height，注册进来的图标都跟着缩放，
   不必每处调用再传一遍尺寸 */
{前缀}.leading svg{{ {样式({
    '宽度':'calc(14px + var(--dsh-content-font-delta, 0px))',
    '高度':'calc(14px + var(--dsh-content-font-delta, 0px))',
})} }}

button{前缀}.leading{{ {样式({'光标':'pointer'})} }}

{前缀}.iconIdle{{ {样式({
    '显示':'inline-flex','不透明度':1,
    '过渡':f'opacity 100{毫秒} ease',
})} }}

{前缀}.chevronHover{{ {样式({
    '定位':'absolute','内嵌':0,'外边距':'auto',
    '不透明度':0,'过渡':f'opacity 100{毫秒} ease',
})} }}

@media (hover: hover){{
    {前缀}.row:hover {前缀}.iconIdle{{ {样式({'不透明度':0})} }}
    {前缀}.row:hover {前缀}.chevronHover{{ {样式({'不透明度':1})} }}
}}

{前缀}.title{{ {样式({
    '弹性':'none',
    '字号':'var(--dsh-content-font-size-secondary, 13px)',
    '行高':'calc(24px + var(--dsh-content-font-delta, 0px))',
    '颜色':'inherit',
})} }}

@media (prefers-reduced-motion: reduce){{
    {前缀}.row,{前缀}.iconIdle,{前缀}.chevronHover{{ {样式({'过渡':'none'})} }}
}}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'披露行样式',
}]
