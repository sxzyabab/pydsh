'Cordis 定义卡的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='ui-cordis-define'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.card{{ {样式({
    '显示':'flex','弹性方向':'column',
})} }}

{前缀}.card .title,{前缀}.card .chevron{{ {样式({
    '颜色':变量('dsw-alias-state-business-primary'),
})} }}

{前缀}.title{{ {样式({
    '弹性':'none','字号':f'14{像素}','字重':500,'行高':f'24{像素}',
})} }}

{前缀}.row{{ {样式({
    '间距':0,
})} }}

{前缀}.separator{{ {样式({
    '弹性':'none','宽度':f'2{像素}','高度':f'2{像素}',
    '边框圆角':f'1{像素}','外边距':f'0 8{像素}',
    '背景':变量('dsw-alias-state-business-primary'),
})} }}

{前缀}.name{{ {样式({
    '弹性':'none','最大宽度':'40%','溢出':'hidden',
    '文本溢出':'ellipsis','空白':'nowrap',
    '字号':f'14{像素}','行高':f'24{像素}',
    '颜色':变量('dsw-alias-label-secondary'),
})} }}

{前缀}.purpose{{ {样式({
    '弹性':'1 1 auto','最小宽度':0,'左外边距':f'8{像素}',
    '溢出':'hidden','文本溢出':'ellipsis','空白':'nowrap',
    '字号':f'13{像素}','行高':f'24{像素}',
    '颜色':变量('dsw-alias-label-tertiary'),
})} }}

{前缀}.errorSummary{{ {样式({
    '弹性':'1 1 auto','最小宽度':0,'溢出':'hidden',
    '文本溢出':'ellipsis','空白':'nowrap',
    '字号':f'14{像素}','行高':f'24{像素}',
    '颜色':变量('dsw-alias-state-error-primary'),
})} }}

{前缀}.requestError{{ {样式({
    '弹性':'none','最大宽度':'40%','溢出':'hidden',
    '左外边距':f'8{像素}','文本溢出':'ellipsis','空白':'nowrap',
    '字号':f'12{像素}','行高':f'24{像素}',
    '颜色':变量('dsw-alias-state-error-primary'),
})} }}

{前缀}.readout{{ {样式({
    '显示':'inline-flex','弹性':'none','交叉轴对齐':'center',
    '左外边距':f'8{像素}',
})} }}

{前缀}.panelHint{{ {样式({
    '外边距':f'4{像素} 0 2{像素} 4{像素}',
    '字号':f'11{像素}','行高':f'16{像素}',
    '颜色':变量('dsw-alias-label-caption'),
})} }}

{前缀}.statusLabel{{ {样式({
    '字号':f'12{像素}','行高':f'24{像素}',
    '颜色':变量('dsw-alias-label-caption'),
})} }}

{前缀}.approvalPrompt{{ {样式({
    '弹性':'none','最大宽度':'40%','溢出':'hidden',
    '左外边距':f'8{像素}','文本溢出':'ellipsis','空白':'nowrap',
    '字号':f'12{像素}','行高':f'24{像素}',
    '颜色':变量('dsw-alias-label-secondary'),
})} }}

{前缀}.notice{{ {样式({
    '弹性':'none','最大宽度':'40%','溢出':'hidden',
    '左外边距':f'8{像素}','文本溢出':'ellipsis','空白':'nowrap',
    '字号':f'12{像素}','行高':f'24{像素}',
    '颜色':变量('dsw-alias-label-caption'),
})} }}

{前缀}.switch{{ {样式({
    '高度':f'22{像素}','内边距':f'0 8{像素}','字号':f'12{像素}',
})} }}

{前缀}.card[data-terminal] .title,
{前缀}.card[data-terminal] .name,
{前缀}.card[data-terminal] .purpose,
{前缀}.card[data-terminal] .statusLabel{{ {样式({
    '颜色':变量('dsw-alias-label-caption'),
})} }}

{前缀}.card[data-terminal] .separator{{ {样式({
    '背景':变量('dsw-alias-label-caption'),
})} }}

{前缀}.bodyWrap{{ {样式({
    '显示':'flex','弹性方向':'column',
})} }}

{前缀}.sourceCard{{ {样式({
    '显示':'flex','弹性方向':'column',
    '外边距':f'4{像素} 0 4{像素} 4{像素}',
})} }}

{前缀}.sourceTabs{{ {样式({
    '显示':'flex','高度':f'32{像素}',
    '下边框':f'0.5{像素} solid var(--dsw-alias-border-l2)',
})} }}

{前缀}.sourceTab{{ {样式({
    '定位':'relative','内边距':f'0 10{像素}','边框':0,
    '背景':'transparent','颜色':变量('dsw-alias-label-tertiary'),
    '光标':'pointer','字体':变量('dsw-font-xs-13'),
})} }}

{前缀}.sourceTab:hover:not(:disabled){{ {样式({
    '背景':变量('dsw-alias-interactive-bg-hover'),
    '颜色':变量('dsw-alias-label-primary'),
})} }}

{前缀}.sourceTab:disabled{{ {样式({
    '光标':'default','不透明度':0.4,
})} }}

{前缀}.sourceTabActive{{ {样式({
    '颜色':变量('dsw-alias-state-business-primary'),
})} }}

{前缀}.sourceTabActive::after{{ {样式({
    '定位':'absolute','右':f'10{像素}','下':0,'左':f'10{像素}',
    '高度':f'2{像素}','边框圆角':f'1{像素} 1{像素} 0 0',
    '背景':变量('dsw-alias-state-business-primary'),'内容':"''",
})} }}

{前缀}.sourceTab:focus-visible{{ {样式({
    '轮廓':f'1{像素} solid var(--dsw-alias-state-business-primary)',
    '轮廓偏移':f'-1{像素}',
})} }}

{前缀}.sourcePanel{{ {样式({
    '最大高度':f'260{像素}','溢出':'auto',
})} }}

{前缀}.sourceCode{{ {样式({
    '外边距':0,
})} }}

{前缀}.codeSection{{ {样式({
    '显示':'flex','弹性方向':'column','最大高度':f'260{像素}',
    '外边距':f'4{像素} 0 4{像素} 4{像素}','溢出':'auto',
})} }}

{前缀}.sectionLabel{{ {样式({
    '弹性':'none','内边距':f'2{像素} 0',
    '字号':f'11{像素}','字重':500,'行高':f'16{像素}',
    '颜色':变量('dsw-alias-label-caption'),
    '文本转换':'uppercase','字间距':'0.04em',
})} }}

{前缀}.output{{ {样式({
    '外边距':0,'内边距':f'8{像素} 10{像素}',
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l1)',
    '边框圆角':f'8{像素}',
    '背景':变量('dsw-alias-markdown-code-block'),
    '空白':'pre-wrap','溢出换行':'anywhere',
    '字体':变量('dsw-font-markdown-code-block-small'),
    '颜色':变量('dsw-alias-label-secondary'),
})} }}

{前缀}.output[data-error]{{ {样式({
    '颜色':变量('dsw-alias-state-error-primary'),
})} }}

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
    '不透明度':0,'过渡':f'opacity 100ms ease',
})} }}

{前缀}.card:hover .inspectButton,
{前缀}.inspectButton:focus-visible{{ {样式({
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
    {前缀}.inspectButton{{ {样式({'过渡':'none'})} }}
}}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'Cordis定义卡样式',
}]
