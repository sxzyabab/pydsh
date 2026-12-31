'技能行的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素,毫秒

__all__=['样式模块','所有样式']

样式模块='skill-row'
前缀=f'[data-dsh-css="{样式模块}"]'

#行高与图标尺寸都跟着正文字号走，所以用算式而不是固定像素
行高算式='calc(24px + var(--dsh-content-font-delta, 0px))'
图标十六算式='calc(16px + var(--dsh-content-font-delta, 0px))'
图标十四算式='calc(14px + var(--dsh-content-font-delta, 0px))'

样式文本=f'''
{前缀}.card{{ {样式({'显示':'flex','弹性方向':'column'})} }}

{前缀}.row{{ {样式({
    '定位':'relative','溢出':'hidden','显示':'flex','交叉轴对齐':'center',
    '宽度':'100%','高度':行高算式,'最小宽度':'0',
    '内边距':'0','边框':'0','背景':'transparent','字体':'inherit',
    '文本对齐':'left','颜色':变量('dsw-alias-label-tertiary'),
    '过渡':f'color {100*毫秒} ease',
})} }}

{前缀}.row:hover{{ {样式({'颜色':变量('dsw-alias-label-secondary')})} }}

button{前缀}.row{{ {样式({'光标':'pointer'})} }}

{前缀}.line{{ {样式({'显示':'flex','交叉轴对齐':'center','最小宽度':'0'})} }}

{前缀}.leading{{ {样式({
    '定位':'relative','弹性':'none',
    '宽度':图标十六算式,'高度':图标十六算式,
    '显示':'inline-flex','交叉轴对齐':'center','主轴对齐':'center',
    '右外边距':f'6{像素}','颜色':'inherit',
})} }}

{前缀}.leading svg{{ {样式({'宽度':图标十四算式,'高度':图标十四算式})} }}

{前缀}.chevron{{ {样式({'颜色':'inherit'})} }}

{前缀}.iconIdle{{ {样式({
    '显示':'inline-flex','不透明度':1,
    '过渡':f'opacity {100*毫秒} ease',
})} }}

{前缀}.chevronHover{{ {样式({
    '定位':'absolute','内嵌':0,'外边距':'auto','不透明度':0,
    '过渡':f'opacity {100*毫秒} ease',
})} }}

{前缀}.row:hover .iconIdle{{ {样式({'不透明度':0})} }}

{前缀}.row:hover .chevronHover{{ {样式({'不透明度':1})} }}

{前缀}.title{{ {样式({
    '弹性':'none',
    '字号':'var(--dsh-content-font-size-secondary, 13px)',
    '行高':行高算式,
})} }}

{前缀}.separator{{ {样式({
    '弹性':'none','宽度':f'2{像素}','高度':f'2{像素}',
    '边框圆角':f'1{像素}','外边距':f'0 8{像素}',
    '背景':变量('dsw-alias-label-caption'),
})} }}

{前缀}.summary{{ {样式({
    '弹性':'1 1 auto','最小宽度':'0','溢出':'hidden',
    '文本溢出':'ellipsis','空白':'nowrap',
    '字号':'var(--dsh-content-font-size-secondary, 13px)',
    '行高':行高算式,
})} }}

{前缀}.errorSummary{{ {样式({'颜色':变量('dsw-alias-state-error-primary')})} }}

{前缀}.stoppedSummary{{ {样式({'颜色':变量('dsw-alias-state-warn-label')})} }}

{前缀}.bodyWrap{{ {样式({'显示':'flex','弹性方向':'column'})} }}

{前缀}.instructionsCard{{ {样式({
    '显示':'flex','弹性方向':'column','最大高度':f'260{像素}',
    '外边距':f'4{像素} 0 4{像素} 4{像素}','溢出':'hidden',
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l1)',
    '边框圆角':变量('dsw-radius-lg'),
    '背景':变量('dsw-alias-markdown-code-block'),
})} }}

{前缀}.instructionsHeader{{ {样式({
    '弹性':'none','内边距':f'8{像素} 12{像素}',
    '下边框':f'0.5{像素} solid var(--dsw-alias-border-l2)',
    '背景':变量('dsw-alias-markdown-code-block-banner'),
    '字号':f'11{像素}','字重':'500','行高':f'16{像素}',
    '颜色':变量('dsw-alias-label-caption'),
    '文本转换':'uppercase','字间距':'0.04em',
})} }}

{前缀}.instructions{{ {样式({
    '最小高度':'0','外边距':'0',
    '内边距':f'10{像素} 12{像素} 12{像素}',
    '溢出':'auto','空白':'pre-wrap','溢出换行':'anywhere',
    '字体':变量('dsw-font-markdown-code-block-small'),
    '颜色':变量('dsw-alias-label-secondary'),
})} }}

{前缀}.instructions[data-error]{{ {样式({
    '颜色':变量('dsw-alias-state-error-primary'),
})} }}

{前缀}.instructions::-webkit-scrollbar-thumb{{ {样式({
    '边框':f'2{像素} solid transparent','背景裁剪':'padding-box',
    '边框圆角':变量('dsw-radius-sm'),
})} }}

{前缀}.instructions::-webkit-scrollbar-track{{ {样式({'外边距':f'6{像素} 0'})} }}

{前缀}.inspectButton{{ {样式({
    '显示':'inline-flex','自身交叉轴对齐':'flex-start',
    '交叉轴对齐':'center','间距':f'4{像素}',
    '外边距':f'4{像素} 0 2{像素} 4{像素}',
    '内边距':f'2{像素} 8{像素}',
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l4)',
    '边框圆角':f'999{像素}','角形状':'round',
    '背景':变量('dsw-alias-bg-base'),
    '颜色':变量('dsw-alias-label-secondary'),
    '字号':f'11{像素}','行高':f'16{像素}','光标':'pointer',
    '不透明度':0,'过渡':f'opacity {100*毫秒} ease',
})} }}

{前缀}.card:hover .inspectButton,{前缀}.inspectButton:focus-visible{{ {样式({
    '不透明度':1,
})} }}

{前缀}.inspectButton:hover{{ {样式({
    '背景':变量('dsw-alias-interactive-bg-hover-solid'),
    '颜色':变量('dsw-alias-label-primary'),
})} }}

{前缀}.visuallyHidden{{ {样式({
    '定位':'absolute','宽度':f'1{像素}','高度':f'1{像素}',
    '溢出':'hidden','裁剪':'rect(0 0 0 0)','空白':'nowrap',
})} }}

@media (prefers-reduced-motion: reduce){{
    {前缀}.row,{前缀}.iconIdle,{前缀}.chevronHover,{前缀}.inspectButton{{ {样式({
        '过渡':'none',
    })} }}
}}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'技能行样式',
}]
