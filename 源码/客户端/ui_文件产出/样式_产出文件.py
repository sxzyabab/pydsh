'对比视图的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素,字号倍

__all__=['样式模块','所有样式']

样式模块='FileDiff'
前缀=f'[data-dsh-css="{样式模块}"]'

#每条选择器只在最左复合选择器上加一次前缀：后代节点由祖先划定作用域
#网格用 max-content 轨道，滚动内容里每一行才画得满
样式文本=f'''
{前缀}.root{{ {样式({
    变量('diff-empty-fill'):'color-mix(in srgb, var(--dsw-alias-interactive-bg-hover) 50%, transparent)',
    '显示':'flex','弹性方向':'column','盒模型':'border-box',
    '宽度':'100%','最小高度':'0',
    '颜色':变量('dsw-alias-label-primary'),
})} }}

{前缀}.header{{ {样式({
    '显示':'flex','弹性':'0 0 auto','间距':f'6{像素}','交叉轴对齐':'center',
    '盒模型':'border-box','高度':f'38{像素}',
    '内边距':f'0 6{像素} 0 8{像素}',
    '下边框':f'0.5{像素} solid var(--dsw-alias-border-l3)',
})} }}

{前缀}.status{{ {样式({
    '显示':'flex','间距':f'12{像素}','交叉轴对齐':'center',
    '外边距':'0','内边距':f'16{像素}','字号':f'13{像素}',
    '颜色':变量('dsw-alias-label-secondary'),
})} }}

{前缀}.status button{{ {样式({
    '内边距':f'2{像素} 10{像素}',
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l2)',
    '边框圆角':变量('dsw-radius-sm'),'背景':'transparent',
    '颜色':变量('dsw-alias-link'),'光标':'pointer',
    '字体':'inherit','字号':f'12{像素}','行高':f'18{像素}',
    '弹性':'none',
})} }}

{前缀}.status button:hover{{ {样式({
    '背景':变量('dsw-alias-interactive-bg-hover'),
})} }}

{前缀}.body{{ {样式({
    '显示':'flex','弹性':'1 1 auto','弹性方向':'column','最小高度':'0',
    '溢出':'auto','内边距':f'8{像素} 0 16{像素}',
    '字体':变量('dsw-font-markdown-code-block'),
})} }}

{前缀}.columns{{ {样式({
    '显示':'grid','弹性':'1 1 auto',
    '网格列模板':'minmax(0, 1fr) minmax(0, 1fr)','最小高度':'0',
})} }}

{前缀}.column,{前缀}.body[data-review-view='unified']:not([data-review-wrap]){{ {样式({
    '显示':'grid','网格列模板':'minmax(max-content, 100%)',
    '交叉轴内容对齐':'start',
})} }}

{前缀}.column{{ {样式({
    '最小宽度':'0','水平溢出':'scroll','过度滚动行为':'none',
})} }}

{前缀}.column + .column{{ {样式({'左边框':f'0.5{像素} solid var(--dsw-alias-border-l3)'})} }}

{前缀}.sideLine{{ {样式({
    '显示':'grid','网格列模板':'3.5em max-content','盒模型':'border-box',
    '最小宽度':'100%','宽度':'max-content','最小高度':f'22{像素}',
    '行高':f'22{像素}','空白':'pre',
})} }}

{前缀}.note{{ {样式({
    '外边距':'0','内边距':f'4{像素} 16{像素} 8{像素}',
    '字体':变量('dsw-font-xs-13'),
    '颜色':变量('dsw-alias-label-tertiary'),
})} }}

{前缀}.hunk{{ {样式({'下外边距':f'8{像素}'})} }}

{前缀}.hunkHeader{{ {样式({
    '内边距':f'4{像素} 16{像素}',
    '颜色':变量('dsw-alias-label-tertiary'),'空白':'pre',
})} }}

{前缀}.line{{ {样式({
    '显示':'grid','网格列模板':'3.5em 3.5em 1.2em minmax(0, 1fr)',
    '盒模型':'border-box','最小高度':f'22{像素}',
    '行高':f'22{像素}','空白':'pre',
})} }}

{前缀}.splitLine{{ {样式({
    '显示':'grid','网格列模板':'minmax(0, 1fr) minmax(0, 1fr)',
    '最小高度':f'22{像素}','行高':f'22{像素}','空白':'pre',
})} }}

{前缀}.cell{{ {样式({
    '显示':'grid','网格列模板':'3.5em minmax(0, 1fr)',
    '盒模型':'border-box','最小宽度':'0',
})} }}

{前缀}.cell + .cell{{ {样式({'左边框':f'0.5{像素} solid var(--dsw-alias-border-l3)'})} }}

{前缀}.number{{ {样式({
    '右内边距':f'8{像素}','颜色':变量('dsw-alias-label-tertiary'),
    '文本对齐':'right','用户选择':'none',
})} }}

{前缀}.sign{{ {样式({'文本对齐':'center','用户选择':'none'})} }}

{前缀}.text{{ {样式({'右内边距':f'16{像素}'})} }}

{前缀}.body[data-review-wrap] .line,{前缀}.body[data-review-wrap] .splitLine{{ {样式({
    '空白':'pre-wrap',
})} }}

{前缀}.body[data-review-wrap] .text{{ {样式({'溢出换行':'anywhere'})} }}

{前缀}.add{{ {样式({
    变量('diff-gutter-fill'):'var(--dsw-alias-file-diff-added-gutter)',
    变量('diff-marker'):'var(--dsw-alias-file-diff-added-marker)',
    '背景':变量('dsw-alias-file-diff-added-bg'),
})} }}

{前缀}.del{{ {样式({
    变量('diff-gutter-fill'):'var(--dsw-alias-file-diff-deleted-gutter)',
    变量('diff-marker'):'var(--dsw-alias-file-diff-deleted-marker)',
    '背景':变量('dsw-alias-file-diff-deleted-bg'),
})} }}

{前缀}.add .number,{前缀}.del .number{{ {样式({
    '背景':'var(--diff-gutter-fill)','颜色':'var(--diff-marker)',
})} }}

{前缀}.add .number:first-child,{前缀}.del .number:first-child{{ {样式({
    '盒阴影':'inset 3px 0 0 var(--diff-marker)',
})} }}

{前缀}.add .sign,{前缀}.del .sign{{ {样式({'颜色':'var(--diff-marker)'})} }}

{前缀}.context .text{{ {样式({'颜色':变量('dsw-alias-label-secondary')})} }}

{前缀}.empty{{ {样式({'背景':'var(--diff-empty-fill)'})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'dsh-file-diff',
}]
