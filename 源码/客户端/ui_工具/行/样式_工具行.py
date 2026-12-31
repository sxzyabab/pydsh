'工具行的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素,毫秒

__all__=['样式模块','所有样式']

样式模块='dsh-tool-row'
前缀=f'[data-dsh-css="{样式模块}"]'

#扫光带宽 300px，与 bash 样例同一套 deepsuite 闪烁几何
扫光宽=f'300{像素}'

# 摘要行、扫光和展开体的类名规则，整段交给页面
样式文本=f'''
/* 工具摘要行：24px 单行 [16 前导] gap6 [标题 14/24] gap8 [2x2 点] gap8 [摘要 FILL 截断] */
{前缀}.root{{ {样式({
    '显示':'flex','弹性方向':'column',
})} }}

{前缀}.row{{ {样式({
    '定位':'relative','溢出':'hidden',
})} }}

/* 运行态扫光：固定宽眩光带从左外滑到右外 */
{前缀}.root[data-state='running'] .row::after{{ {样式({
    '内容':"''",'定位':'absolute','上':0,'下':0,'左':0,
    '宽度':扫光宽,
    '背景':'linear-gradient(90deg, transparent 0%, color-mix(in srgb, var(--dsw-alias-bg-base) 60%, transparent) 55%, transparent 100%)',
    '动画':f'{样式模块}-dsh-tool-row-sweep 2.6s ease-out infinite',
    '指针事件':'none',
})} }}

@keyframes {样式模块}-dsh-tool-row-sweep{{
    0%{{ {样式({'左':f'-300{像素}'})} }}
    90%, 100%{{ {样式({'左':'100%'})} }}
}}

{前缀}.leading{{ {样式({
    '弹性收缩':0,
})} }}

/* Cordis 生命周期工具：共用业务色与加粗标题 */
{前缀}.root[data-tool^='cordis_'] .leading,{前缀}.root[data-tool^='cordis_'] .title{{ {样式({
    '颜色':变量('dsw-alias-state-business-primary'),
})} }}

{前缀}.root[data-tool^='cordis_'] .title{{ {样式({
    '字重':500,
})} }}

{前缀}.root[data-tool^='cordis_'] .sep{{ {样式({
    '背景':变量('dsw-alias-state-business-primary'),
})} }}

{前缀}.chevron{{ {样式({
    '颜色':变量('dsw-alias-label-secondary'),
})} }}

{前缀}.title{{ {样式({
    '字重':400,
})} }}

{前缀}.sep{{ {样式({
    '弹性':'none','宽度':f'2{像素}','高度':f'2{像素}',
    '边框圆角':f'1{像素}','外边距':f'0 8{像素}',
    '背景':变量('dsw-alias-label-caption'),
})} }}

{前缀}.summary{{ {样式({
    '弹性':'1 1 auto','最小宽度':0,'溢出':'hidden',
    '文本溢出':'ellipsis','空白':'nowrap',
    '字号':f'14{像素}','行高':f'24{像素}',
    '颜色':变量('dsw-alias-label-tertiary'),
})} }}

/* 摘要后缀不进省略号，窄行仍整段可见 */
{前缀}.summarySuffix{{ {样式({
    '弹性':'none','左外边距':f'4{像素}','空白':'nowrap',
    '字号':f'14{像素}','行高':f'24{像素}',
    '颜色':变量('dsw-alias-label-tertiary'),
})} }}

/* 文件工具路径：几何同 .summary，常驻下划线 */
{前缀}.fileLink{{ {样式({
    '弹性':'1 1 auto','最小宽度':0,'溢出':'hidden',
    '文本溢出':'ellipsis','空白':'nowrap',
    '外边距':0,'内边距':0,'边框':'none','背景':'none',
    '字体':'inherit','文本对齐':'left',
    '字号':f'14{像素}','行高':f'24{像素}',
    '颜色':变量('dsw-alias-label-secondary'),
    '文本装饰':'underline',
    '文本装饰颜色':变量('dsw-alias-label-quaternary'),
    '下划线偏移':f'3{像素}','光标':'pointer',
})} }}

{前缀}.fileLink:hover{{ {样式({
    '颜色':变量('dsw-alias-label-primary'),
    '文本装饰颜色':'currentColor',
})} }}

{前缀}.errorSummary{{ {样式({
    '颜色':变量('dsw-alias-state-error-primary'),
})} }}

{前缀}.bodyWrap{{ {样式({
    '显示':'flex','弹性方向':'column',
})} }}

/* 悬停露出的检视胶囊：实流占位，不挪布局 */
{前缀}.inspectButton{{ {样式({
    '显示':'inline-flex','自身交叉轴对齐':'flex-start',
    '交叉轴对齐':'center','间距':f'4{像素}',
    '外边距':f'4{像素} 0 2{像素} 4{像素}','内边距':f'2{像素} 8{像素}',
    '边框':f'1{像素} solid var(--dsw-alias-border-l2)',
    '边框圆角':f'999{像素}','角形状':'round',
    '背景':变量('dsw-alias-bg-base'),
    '颜色':变量('dsw-alias-label-secondary'),
    '字号':f'11{像素}','行高':f'16{像素}','光标':'pointer',
    '不透明度':0,'过渡':f'opacity {100*毫秒} ease',
})} }}

{前缀}.root:hover .inspectButton,{前缀}.inspectButton:focus-visible{{ {样式({
    '不透明度':1,
})} }}

{前缀}.inspectButton:hover{{ {样式({
    '背景':变量('dsw-alias-interactive-bg-hover-solid'),
    '颜色':变量('dsw-alias-label-primary'),
})} }}

{前缀}.bodyScroll{{ {样式({
    '最大高度':f'260{像素}','垂直溢出':'auto',
})} }}

{前缀}.ioCard{{ {样式({
    '显示':'flex','弹性方向':'column',
    '外边距':f'4{像素} 0 4{像素} 4{像素}',
    '边框':f'1{像素} solid var(--dsw-alias-border-l1)',
    '边框圆角':f'12{像素}',
    '背景':变量('dsw-alias-markdown-code-block'),
    '字体':变量('dsw-font-markdown-code-block-small'),
})} }}

{前缀}.ioSection{{ {样式({
    '显示':'grid','网格列模板':'max-content 1fr','列间距':f'14{像素}',
    '交叉轴对齐':'baseline','内边距':f'12{像素} 16{像素}',
    '最大高度':f'150{像素}','垂直溢出':'auto',
})} }}

{前缀}.ioSection::-webkit-scrollbar-thumb{{ {样式({
    '边框':f'2{像素} solid transparent','背景裁剪':'padding-box',
    '边框圆角':f'6{像素}',
})} }}

{前缀}.ioSection::-webkit-scrollbar-track{{ {样式({
    '外边距':f'6{像素} 0',
})} }}

{前缀}.ioLabel{{ {样式({
    '定位':'sticky','上':0,'自身交叉轴对齐':'start',
    '颜色':变量('dsw-alias-label-caption'),
})} }}

{前缀}.ioDivider{{ {样式({
    '弹性':'none','高度':f'1{像素}',
    '背景':变量('dsw-alias-border-l2'),
})} }}

{前缀}.ioText{{ {样式({
    '最小宽度':0,'空白':'pre-wrap','断词':'break-word',
    '颜色':变量('dsw-alias-label-secondary'),
})} }}

{前缀}.ioText[data-error]{{ {样式({
    '颜色':变量('dsw-alias-state-error-primary'),
})} }}

{前缀}.codeBody,{前缀}.terminalBody,{前缀}.diffBody,{前缀}.readBody,{前缀}.imageBody,{前缀}.searchBody,{前缀}.webBody{{ {样式({
    '外边距':f'4{像素} 0 4{像素} 4{像素}',
})} }}

{前缀}.searchRecovery{{ {样式({
    '外边距':f'4{像素} 0 4{像素} 4{像素}',
    '空白':'pre-wrap','溢出换行':'anywhere',
    '字体':变量('dsw-font-xs-13'),
    '颜色':变量('dsw-alias-label-tertiary'),
})} }}

{前缀}.imageMeta{{ {样式({
    '上外边距':f'4{像素}',
    '空白':'pre-wrap','溢出换行':'anywhere',
    '字体':变量('dsw-font-markdown-code-block-small'),
    '颜色':变量('dsw-alias-label-tertiary'),
})} }}

{前缀}.imageExtra{{ {样式({
    '上外边距':f'4{像素}',
    '空白':'pre-wrap','溢出换行':'anywhere',
    '字体':变量('dsw-font-xs-13'),
    '颜色':变量('dsw-alias-label-tertiary'),
})} }}

{前缀}.codeBody{{ {样式({
    变量('dsl-code-block-content-font'):变量('dsw-font-markdown-code-block-small'),
})} }}

{前缀}.terminalBody{{ {样式({
    变量('dsl-terminal-font'):变量('dsw-font-markdown-code-block-small'),
    变量('dsl-terminal-line-height'):f'18{像素}',
    变量('dsl-terminal-output-max-height'):f'224{像素}',
    '边框':f'1{像素} solid var(--dsw-alias-border-l1)',
})} }}

{前缀}.visuallyHidden{{ {样式({
    '定位':'absolute','宽度':f'1{像素}','高度':f'1{像素}',
    '溢出':'hidden','裁剪':'rect(0 0 0 0)','空白':'nowrap',
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'dsh-tool-row',
}]
