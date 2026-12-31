'预设分区的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='agent-preset-section'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.section{{ {样式({
    '显示':'flex','弹性方向':'column','间距':f'12{像素}',
    '最大宽度':f'720{像素}','颜色':变量('dsw-alias-label-primary'),
})} }}

{前缀}.title{{ {样式({
    '外边距':0,'字号':f'18{像素}','字重':600,
})} }}

{前缀}.intro{{ {样式({
    '外边距':0,'字号':f'13{像素}','颜色':变量('dsw-alias-label-tertiary'),
})} }}

{前缀}.group{{ {样式({
    '显示':'flex','弹性方向':'column','间距':f'10{像素}',
})} }}

{前缀}.group + {前缀}.group{{ {样式({
    '上外边距':f'20{像素}',
})} }}

{前缀}.groupHead{{ {样式({
    '外边距':0,'字号':f'12{像素}','字重':600,
    '字间距':'.06em','文本转换':'uppercase',
    '颜色':变量('dsw-alias-label-tertiary'),
})} }}

{前缀}.cards{{ {样式({
    '列表样式':'none','外边距':0,'内边距':0,'显示':'grid',
    '网格列模板':'repeat(auto-fill, minmax(268px, 1fr))',
    '间距':f'12{像素}',
})} }}

{前缀}.card{{ {样式({
    '边框':f'0.5{像素} solid var(--dsw-alias-settings-card-stroke)',
    '边框圆角':变量('dsw-radius-xl'),
    '显示':'flex','弹性方向':'column',
    '背景':变量('dsw-alias-settings-card-fill'),
    '过渡':'border-color .16s, background .16s',
})} }}

{前缀}.card:hover:not({前缀}.cardActive){{ {样式({
    '背景':变量('dsw-alias-interactive-bg-hover'),
})} }}

{前缀}.cardActive{{ {样式({
    '背景':变量('dsw-alias-bg-module-platform'),
    '边框颜色':变量('dsw-static-neutral-bluish-400'),
})} }}

{前缀}.cardBroken{{ {样式({
    '边框颜色':变量('dsw-alias-state-error-primary'),
})} }}

{前缀}.cardBroken:hover{{ {样式({
    '边框颜色':变量('dsw-alias-state-error-primary'),
})} }}

{前缀}.brokenBadge{{ {样式({
    '边框圆角':'999px','角形状':'round','内边距':f'1{像素} 8{像素}',
    '字号':f'11{像素}','行高':f'17{像素}','空白':'nowrap','字重':500,
    '背景':变量('dsw-alias-state-error-primary'),
    '颜色':变量('dsw-alias-bg-layer-3'),
})} }}

{前缀}.cardBadge{{ {样式({
    '边框圆角':'999px','角形状':'round','内边距':f'1{像素} 8{像素}',
    '字号':f'11{像素}','行高':f'17{像素}','空白':'nowrap','字重':500,
})} }}

{前缀}.cardBadge[data-tone='outline']{{ {样式({
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l4)',
    '颜色':变量('dsw-alias-label-tertiary'),
})} }}

{前缀}.cardBadge[data-tone='solid']{{ {样式({
    '背景':变量('dsw-alias-label-primary'),
    '颜色':变量('dsw-alias-bg-layer-3'),
})} }}

{前缀}.brokenTip{{ {样式({
    '定位':'absolute','上':'calc(100% + 6px)','左':0,'层叠顺序':1,
    '宽度':'max-content','最大宽度':'100%','内边距':f'6{像素} 8{像素}',
    '边框圆角':变量('dsw-radius-sm'),
    '背景':变量('dsw-alias-label-primary'),
    '颜色':变量('dsw-alias-bg-layer-3'),
    '字号':f'11{像素}','字重':400,'行高':1.5,'文本对齐':'left',
    '空白':'pre-line','溢出换行':'anywhere',
    '不透明度':0,'指针事件':'none','过渡':'opacity .12s',
})} }}

{前缀}.brokenBadge:hover {前缀}.brokenTip,{前缀}.cardMain:focus-visible {前缀}.brokenTip{{ {样式({
    '不透明度':1,
})} }}

{前缀}.cardMain[aria-disabled='true']{{ {样式({'光标':'default'})} }}

{前缀}.cardMain:focus-visible{{ {样式({
    '轮廓':'var(--dsw-focus-ring-width) solid var(--dsw-focus-ring-color, var(--dsw-alias-state-business-primary))',
    '轮廓偏移':f'-2{像素}',
})} }}

{前缀}.cardBrokenReason{{ {样式({
    '定位':'absolute','宽度':f'1{像素}','高度':f'1{像素}',
    '溢出':'hidden','裁剪':'rect(0 0 0 0)','空白':'nowrap',
})} }}

{前缀}.cardMain{{ {样式({
    '弹性':1,'外观':'none','边框':0,'背景':'none','字体':'inherit',
    '颜色':'inherit','文本对齐':'left','光标':'pointer',
    '显示':'flex','弹性方向':'column','间距':f'12{像素}',
    '内边距':f'14{像素} 16{像素} 12{像素}',
    '边框圆角':'var(--dsw-radius-xl) var(--dsw-radius-xl) 0 0',
})} }}

{前缀}.cardMain:disabled{{ {样式({'光标':'default'})} }}

{前缀}.cardHead{{ {样式({
    '显示':'flex','交叉轴对齐':'flex-start','间距':f'12{像素}',
    '定位':'relative',
})} }}

{前缀}.cardIdentity{{ {样式({
    '弹性':1,'最小宽度':'0','显示':'flex','交叉轴对齐':'center','间距':f'6{像素}',
})} }}

{前缀}.cardName{{ {样式({
    '最小宽度':'0','字号':f'15{像素}','字重':600,'行高':1.4,
    '溢出':'hidden','文本溢出':'ellipsis','空白':'nowrap',
})} }}

{前缀}.cardDesc{{ {样式({
    '块向外边距':'auto','字号':f'13{像素}','行高':1.55,
    '颜色':变量('dsw-alias-label-secondary'),
    '显示':'-webkit-box','-webkit-box-orient':'vertical','-webkit-line-clamp':4,
    '溢出':'hidden','溢出换行':'anywhere',
})} }}

{前缀}.cardId{{ {样式({
    '弹性收缩':0,'最大宽度':'35%',
    '字体族':'var(--dsw-font-mono, ui-monospace, SFMono-Regular, Menlo, monospace)',
    '字号':f'11{像素}','行高':f'21{像素}',
    '颜色':变量('dsw-alias-label-tertiary'),
    '溢出':'hidden','文本溢出':'ellipsis','空白':'nowrap',
})} }}

{前缀}.cardFoot{{ {样式({
    '显示':'flex','交叉轴对齐':'center','弹性换行':'wrap','主轴对齐':'flex-end',
    '间距':f'2{像素}','内边距':f'6{像素} 10{像素}',
    '上边框':f'0.5{像素} solid var(--dsw-alias-border-l2)',
})} }}

{前缀}.cardHelp{{ {样式({
    '显示':'flex','交叉轴对齐':'center','间距':f'4{像素}','右外边距':'auto',
})} }}

{前缀}.helpButton{{ {样式({
    '内边距':f'5{像素} 6{像素}','最小高度':f'28{像素}',
    '字号':f'12{像素}','字重':400,
    '颜色':变量('dsw-alias-label-tertiary'),
})} }}

{前缀}.helpButton:hover,{前缀}.helpButton:focus-visible{{ {样式({
    '颜色':变量('dsw-alias-label-primary'),
})} }}

{前缀}.iconButton{{ {样式({
    '定位':'relative','外观':'none','边框':0,
    '边框圆角':变量('dsw-radius-sm'),'内边距':f'6{像素}',
    '背景':'none','颜色':变量('dsw-alias-label-tertiary'),
    '光标':'pointer','显示':'inline-flex','交叉轴对齐':'center',
})} }}

{前缀}.iconButton:hover{{ {样式({
    '背景':变量('dsw-alias-bg-layer-1'),
    '颜色':变量('dsw-alias-label-primary'),
})} }}

{前缀}.iconButton:focus-visible{{ {样式({
    '轮廓':'var(--dsw-focus-ring-width) solid var(--dsw-focus-ring-color, var(--dsw-alias-state-business-primary))',
    '轮廓偏移':f'-1{像素}',
})} }}

{前缀}.iconButton::after{{ {样式({
    '内容':'attr(data-tip)','定位':'absolute','下':'calc(100% + 6px)',
    '左':'50%','变换':'translateX(-50%)','内边距':f'3{像素} 8{像素}',
    '边框圆角':变量('dsw-radius-sm'),
    '背景':变量('dsw-alias-label-primary'),
    '颜色':变量('dsw-alias-bg-layer-3'),
    '字号':f'11{像素}','行高':f'17{像素}','空白':'nowrap',
    '不透明度':0,'指针事件':'none','过渡':'opacity .12s',
})} }}

{前缀}.iconButton:hover::after,{前缀}.iconButton:focus-visible::after{{ {样式({
    '不透明度':1,
})} }}

/* 双类：对话框是 浮层 建的，带的是浮层模块的标记，所以这里必须用浮层的作用域 */
[data-dsh-css="agent-preset-overlay"].dialog.viewerDialog{{ {样式({
    '宽度':'min(720px, 100%)',
})} }}

{前缀}.viewer{{ {样式({
    '内边距':f'0 24{像素} 24{像素}',
})} }}

{前缀}.loading{{ {样式({
    '显示':'flex','交叉轴对齐':'center','间距':f'8{像素}',
    '字号':f'13{像素}','颜色':变量('dsw-alias-label-secondary'),
})} }}

{前缀}.loading > svg{{ {样式({
    '弹性':'none',
    '动画':f'{样式模块}-viewer-spin 0.9s linear infinite',
})} }}

@keyframes {样式模块}-viewer-spin{{
    to{{ {样式({'变换':'rotate(360deg)'})} }}
}}

@media (prefers-reduced-motion: reduce){{
    {前缀}.loading > svg{{ {样式({'动画':'none'})} }}
}}

{前缀}.viewerCode{{ {样式({
    '外边距':0,'内边距':f'12{像素}',
    '最大高度':'min(60vh, 560px)','溢出':'auto',
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l4)',
    '边框圆角':变量('dsw-radius-lg'),
    '背景':变量('dsw-alias-bg-layer-2'),
    '颜色':变量('dsw-alias-label-secondary'),
    '字体族':'var(--dsw-font-mono, ui-monospace, SFMono-Regular, Menlo, monospace)',
    '字号':f'12.5{像素}','行高':1.5,'空白':'pre','制表符尺寸':2,
    变量('dsh-scrollbar-thumb'):变量('dsw-alias-scrollbar-bg-l2'),
    变量('dsh-scrollbar-thumb-hover'):变量('dsw-alias-scrollbar-hover-l2'),
})} }}

{前缀}.error{{ {样式({
    '外边距':0,'字号':f'12{像素}',
    '颜色':变量('dsw-alias-state-error-primary'),
})} }}

{前缀}.creatorButton{{ {样式({
    '盒模型':'border-box','自身对齐':'stretch',
    '显示':'flex','交叉轴对齐':'center','主轴对齐':'center','间距':f'6{像素}',
    '高度':f'44{像素}',
    '边框':f'1{像素} dashed var(--dsw-alias-border-l3)',
    '边框圆角':变量('dsw-radius-lg'),
    '字体':'inherit','字号':f'14{像素}','行高':f'22{像素}',
    '背景':'transparent','颜色':变量('dsw-alias-label-primary'),
    '光标':'pointer',
})} }}

{前缀}.creatorButton:hover:not(:disabled){{ {样式({
    '背景':变量('dsw-alias-interactive-bg-hover'),
})} }}

{前缀}.creatorButton:disabled{{ {样式({
    '不透明度':0.4,'光标':'default',
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'预设分区样式',
}]
