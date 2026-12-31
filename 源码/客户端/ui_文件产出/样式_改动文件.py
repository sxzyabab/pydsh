'改动文件卡的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素,毫秒

__all__=['样式模块','所有样式']

样式模块='ChangedFiles'
前缀=f'[data-dsh-css="{样式模块}"]'

#最左复合选择器是 :global 时，前缀落在紧随其后的第一个类上
样式文本=f'''
{前缀}.card{{ {样式({
    变量('changes-fill'):'var(--dsw-static-neutral-50)',
    变量('changes-hover'):'var(--dsw-static-neutral-100)',
    '显示':'flex','弹性方向':'column','最小宽度':'0',
    '上外边距':f'4{像素}','溢出':'hidden',
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l2)',
    '边框圆角':变量('dsw-radius-lg'),
    '背景':变量('dsw-alias-bg-layer-1'),
    '颜色':变量('dsw-alias-label-primary'),
})} }}

{前缀}.card[data-single='true']{{ {样式({'边框颜色':变量('dsw-alias-border-l1')})} }}

:global(body[data-ds-dark-theme]) {前缀}.card{{ {样式({
    变量('changes-fill'):'var(--dsw-static-neutral-850)',
    变量('changes-hover'):'var(--dsw-static-neutral-800)',
})} }}

{前缀}.header{{ {样式({
    '显示':'flex','交叉轴对齐':'center','间距':f'10{像素}',
    '盒模型':'border-box','宽度':'100%','最小宽度':'0',
    '高度':f'60{像素}','外边距':'0','内边距':f'8{像素} 10{像素}',
    '边框':'0','背景':'var(--changes-fill)',
    '颜色':'inherit','字体':'inherit','文本对齐':'left',
})} }}

button{前缀}.header{{ {样式({
    '光标':'pointer','过渡':f'background-color {120*毫秒} ease',
})} }}

button{前缀}.header:hover:not(:disabled),button{前缀}.header:focus-visible{{ {样式({
    '背景':'var(--changes-hover)',
})} }}

button{前缀}.header:focus-visible{{ {样式({
    '轮廓':'none',
    '盒阴影':'inset 0 0 0 2px var(--dsw-focus-ring-color, var(--dsw-alias-state-business-primary))',
})} }}

button{前缀}.header:disabled{{ {样式({'光标':'progress'})} }}

{前缀}.tile{{ {样式({
    '显示':'grid','弹性':'none','项目简写对齐':'center',
    '盒模型':'border-box','宽度':f'40{像素}','高度':f'40{像素}',
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l1)',
    '边框圆角':f'10{像素}',
    '背景':'color-mix(in srgb, var(--dsw-static-neutral-00) 50%, transparent)',
})} }}

:global(body[data-ds-dark-theme]) {前缀}.tile{{ {样式({
    '背景':'color-mix(in srgb, var(--dsw-static-neutral-00) 5%, transparent)',
})} }}

{前缀}.titles{{ {样式({
    '显示':'flex','弹性':'1','弹性方向':'column','最小宽度':'0',
})} }}

{前缀}.title{{ {样式({
    '溢出':'hidden','字号':f'13{像素}','字重':'500','行高':f'20{像素}',
    '文本溢出':'ellipsis','空白':'nowrap',
})} }}

{前缀}.stat{{ {样式({
    '显示':'inline-flex','字号':f'10{像素}','行高':f'16{像素}',
    '颜色':变量('dsw-alias-label-tertiary'),
})} }}

{前缀}.statCounts{{ {样式({
    '显示':'inline-flex','间距':f'6{像素}',
    '字体族':变量('ds-font-family-code'),
})} }}

{前缀}.previewHint{{ {样式({'显示':'none'})} }}

{前缀}.header:hover .statCounts,{前缀}.header:focus-visible .statCounts{{ {样式({
    '显示':'none',
})} }}

{前缀}.header:hover .previewHint,{前缀}.header:focus-visible .previewHint{{ {样式({
    '显示':'inline',
})} }}

{前缀}.stat[data-error='true'],{前缀}.counts[data-error='true']{{ {样式({
    '颜色':变量('dsw-alias-state-error-primary'),
})} }}

{前缀}.added{{ {样式({'颜色':变量('dsw-alias-state-success-primary')})} }}

{前缀}.deleted{{ {样式({'颜色':变量('dsw-alias-state-error-primary')})} }}

{前缀}.list{{ {样式({
    '外边距':'0','内边距':'0','列表样式':'none',
    '上边框':f'0.5{像素} solid var(--dsw-alias-border-l2)',
})} }}

{前缀}.row{{ {样式({
    '显示':'flex','交叉轴对齐':'center','主轴对齐':'space-between',
    '间距':f'10{像素}','盒模型':'border-box','宽度':'100%',
    '最小宽度':'0','最小高度':f'24{像素}','外边距':'0',
    '内边距':f'7{像素} 18{像素} 7{像素} 14{像素}','边框':'0',
    '背景':'transparent','颜色':变量('dsw-alias-label-tertiary'),
    '光标':'pointer','字体族':变量('ds-font-family-code'),
    '字号':f'11{像素}','行高':f'18{像素}','文本对齐':'left',
})} }}

{前缀}.row:hover:not(:disabled),{前缀}.row:focus-visible{{ {样式({
    '背景':变量('dsw-alias-interactive-bg-hover'),
})} }}

{前缀}.row:focus-visible{{ {样式({
    '轮廓':'none',
    '盒阴影':'inset 0 0 0 2px var(--dsw-focus-ring-color, var(--dsw-alias-state-business-primary))',
})} }}

{前缀}.row:disabled{{ {样式({'光标':'progress'})} }}

{前缀}.path{{ {样式({
    '最小宽度':'0','溢出':'hidden',
    '字体族':变量('dsw-font-family'),
    '字号':f'12{像素}','文本溢出':'ellipsis','空白':'nowrap',
})} }}

{前缀}.counts{{ {样式({
    '显示':'inline-flex','弹性':'none','间距':f'6{像素}',
    '空白':'nowrap','颜色':变量('dsw-alias-label-tertiary'),
})} }}

{前缀}.toggle{{ {样式({
    '显示':'inline-flex','交叉轴对齐':'center','主轴对齐':'flex-start',
    '间距':f'4{像素}','盒模型':'border-box','宽度':'100%',
    '外边距':'0','内边距':f'10{像素} 18{像素} 10{像素} 14{像素}',
    '边框':'0','背景':'transparent',
    '颜色':变量('dsw-alias-label-tertiary'),'光标':'pointer',
    '字体':'inherit','字号':f'12{像素}','行高':f'18{像素}',
    '文本对齐':'left',
})} }}

{前缀}.toggle:hover{{ {样式({'背景':变量('dsw-alias-interactive-bg-hover')})} }}

{前缀}.toggle svg{{ {样式({'弹性':'none','宽度':f'14{像素}','高度':f'14{像素}'})} }}

@media (pointer: coarse){{
    {前缀}.row,{前缀}.toggle{{ {样式({'最小高度':f'44{像素}'})} }}
}}

{前缀}.preview{{ {样式({'最大高度':'100%','溢出':'hidden'})} }}

{前缀}.previewPath{{ {样式({
    '弹性':'1 1 auto','最小宽度':'0','水平溢出':'auto','垂直溢出':'hidden',
    '颜色':变量('dsw-alias-label-tertiary'),
    '字体族':变量('ds-font-family-code'),
    '字号':f'12{像素}','行高':f'20{像素}','空白':'nowrap',
})} }}

{前缀}.preview [data-diff-note='metadata'],{前缀}.preview [data-diff-hunk-header]{{ {样式({
    '显示':'none',
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'dsh-changed-files',
}]
