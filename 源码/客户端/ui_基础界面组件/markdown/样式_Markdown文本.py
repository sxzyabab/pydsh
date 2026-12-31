'Markdown文本的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素,视口宽

__all__=['样式模块','所有样式']

样式模块='markdown'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.markdown{{ {样式({
    '最小宽度':0,'溢出换行':'anywhere',
    '字体':变量('dsw-font-markdown-base'),
    '颜色':变量('dsw-alias-label-primary'),
})} }}

{前缀}.markdown strong{{ {样式({'字重':600})} }}

{前缀}.markdown h1{{ {样式({
    '字体':变量('dsw-font-markdown-h1'),
    '外边距':f'32{像素} 0 16{像素}',
})} }}

{前缀}.markdown h2{{ {样式({
    '字体':变量('dsw-font-markdown-h2'),
    '外边距':f'32{像素} 0 16{像素}',
})} }}

{前缀}.markdown h3{{ {样式({
    '字体':变量('dsw-font-markdown-h3'),
    '外边距':f'32{像素} 0 16{像素}',
})} }}

{前缀}.markdown h4{{ {样式({
    '字体':变量('dsw-font-markdown-h4'),
    '外边距':f'16{像素} 0',
})} }}

{前缀}.markdown :where(h5, h6){{ {样式({
    '字体':变量('dsw-font-markdown-base-strong'),
    '外边距':f'16{像素} 0',
})} }}

{前缀}.markdown :where(h1, h2, h3, h4, h5, h6) strong{{ {样式({
    '字重':'inherit',
})} }}

{前缀}.markdown p{{ {样式({'外边距':f'16{像素} 0'})} }}

{前缀}.markdown :where(h4, h5, h6) + :where(ul, ol){{ {样式({
    '上外边距':f'8{像素}',
})} }}

{前缀}.markdown :where(h4, h5, h6):has(+ :where(ul, ol)){{ {样式({
    '下外边距':f'8{像素}',
})} }}

{前缀}.markdown a{{ {样式({
    '颜色':变量('dsw-alias-state-business-primary'),
    '过渡':'box-shadow var(--ds-transition-duration) var(--ds-ease-in-out)',
    '定位':'relative','文本装饰':'none',
    '左边框':f'3{像素} solid rgb(255 255 255 / 0)',
    '右边框':f'3{像素} solid rgb(255 255 255 / 0)',
    '上边框':f'2{像素} solid rgb(255 255 255 / 0)',
    '下边框':f'2{像素} solid rgb(255 255 255 / 0)',
    '左外边距':f'-3{像素}','右外边距':f'-3{像素}',
})} }}

{前缀}.markdown a:hover,{前缀}.markdown a:focus{{ {样式({
    '轮廓':'none',
    '文本装饰':'underline var(--dsw-alias-state-business-primary)',
})} }}

{前缀}.markdown a:focus-visible{{ {样式({
    '盒阴影':f'0 0 0 2{像素} var(--dsw-alias-state-business-primary)',
})} }}

{前缀}.markdown :where(ul, ol){{ {样式({
    '外边距':f'16{像素} 0','左内边距':f'18{像素}',
})} }}

{前缀}.markdown li:not(:first-child){{ {样式({'上外边距':f'6{像素}'})} }}

{前缀}.markdown li > :where(ul, ol){{ {样式({'上外边距':f'4{像素}'})} }}

{前缀}.markdown li::marker{{ {样式({
    '行高':f'28{像素}','颜色':变量('dsw-alias-label-secondary'),
})} }}

{前缀}.markdown :where(ul, ol) ol{{ {样式({
    '列表标记位置':'inside','左内边距':0,
})} }}

{前缀}.markdown :where(ul, ol) ol li p{{ {样式({'显示':'inline'})} }}

{前缀}.markdown li > p{{ {样式({'外边距':f'8{像素} 0'})} }}

{前缀}.markdown li > *:first-child{{ {样式({'上外边距':0})} }}

{前缀}.markdown li > *:last-child:not(:global(.md-code-block)){{ {样式({
    '下外边距':0,
})} }}

{前缀}.markdown hr{{ {样式({
    '显示':'block','边框':'none','高度':f'1{像素}',
    '外边距':f'32{像素} 0','背景':变量('dsw-alias-border-l2'),
})} }}

{前缀}.markdown blockquote{{ {样式({
    '左边框':f'2{像素} solid var(--dsw-alias-label-caption)',
    '外边距':f'16{像素} 0 0','左内边距':f'14{像素}',
})} }}

{前缀}.markdown pre{{ {样式({
    '外边距':f'16{像素} 0',
    '字体族':变量('ds-font-family-code'),'溢出':'auto',
})} }}

{前缀}.markdown :not(pre) > code{{ {样式({
    '显示':'inline-flex','交叉轴对齐':'center','盒模型':'border-box',
    '字体':变量('dsw-font-markdown-code'),
    '字体族':变量('ds-font-family-code'),
    '字号':'0.875em !important',
    '空白':'pre-wrap',
    '背景颜色':变量('dsw-alias-markdown-inline-code'),
    '边框圆角':f'6{像素}','内边距':f'0 5{像素}',
})} }}

{前缀}.markdown :where(h1, h2, h3, h4, h5, h6) code{{ {样式({
    '字体':'inherit','字体族':变量('ds-font-family-code'),
})} }}

{前缀}.markdown :global(.katex-display){{ {样式({
    '最大宽度':'100%','水平溢出':'auto','垂直溢出':'hidden',
})} }}

{前缀}.markdown input[type='checkbox']{{ {样式({
    '外边距':f'0 8{像素} 0 0',
    '强调色':变量('dsw-alias-label-secondary'),
})} }}

{前缀}.tableScroll{{ {样式({
    '最大宽度':'100%','水平溢出':'auto','水平过度滚动':'contain',
})} }}

{前缀}.tableScroll table{{ {样式({
    '边框合并':'collapse','宽度':'max-content','最大宽度':'max-content',
})} }}

{前缀}.tableScroll th{{ {样式({
    '文本对齐':'start','内边距':f'10{像素} 16{像素}',
    '下边框':f'1{像素} solid var(--dsw-alias-border-l3)',
    '上边框':'none','字体':变量('dsw-font-markdown-table-head'),
    '最大宽度':f'min(30{视口宽}, 320{像素})','最小宽度':f'100{像素}',
})} }}

{前缀}.tableScroll td{{ {样式({
    '内边距':f'10{像素} 16{像素}',
    '下边框':f'1{像素} solid var(--dsw-alias-border-l2)',
    '字体':变量('dsw-font-markdown-table'),
    '最大宽度':f'min(30{视口宽}, 320{像素})','最小宽度':f'100{像素}',
})} }}

{前缀}.tableScroll th:first-child,{前缀}.tableScroll td:first-child{{ {样式({
    '左内边距':0,
})} }}

{前缀}.tableScroll td:last-child{{ {样式({'右内边距':0})} }}

{前缀}.tableScroll table code{{ {样式({'字号':f'13{像素}'})} }}

{前缀}.markdown > *:first-child,{前缀}.markdown p:first-child{{ {样式({
    '上外边距':'0 !important',
})} }}

{前缀}.markdown > *:last-child,{前缀}.markdown p:last-child{{ {样式({
    '下外边距':'0 !important',
})} }}

{前缀}.imageAlt{{ {样式({
    '颜色':变量('dsw-alias-label-tertiary'),'字体样式':'italic',
})} }}

{前缀}.image{{ {样式({
    '显示':'block','宽度':'auto','最大宽度':'100%','高度':'auto',
    '外边距':0,'边框圆角':f'8{像素}',
    '背景':变量('dsw-alias-bg-base'),'对象适应':'contain',
})} }}

{前缀}.fileMention{{ {样式({
    '外边距':0,'内边距':0,'边框':'none','背景':'none',
    '字体':'inherit','颜色':变量('dsw-alias-state-business-primary'),
    '文本装饰':'none','光标':'pointer',
})} }}

{前缀}.fileMention:hover,{前缀}.fileMention:focus{{ {样式({
    '轮廓':'none',
    '文本装饰':'underline var(--dsw-alias-state-business-primary)',
    '下划线偏移':f'3{像素}',
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'Markdown文本样式',
}]
