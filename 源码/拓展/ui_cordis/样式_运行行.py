'Cordis 运行卡的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='ui-cordis-run'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.card{{ {样式({
    '显示':'flex','弹性方向':'column','间距':f'8{像素}',
})} }}

{前缀}.row{{ {样式({
    '显示':'flex','交叉轴对齐':'center','最小高度':f'32{像素}',
})} }}

{前缀}.icon{{ {样式({
    '显示':'inline-flex','弹性':'none','右外边距':f'8{像素}',
    '颜色':变量('dsw-alias-state-business-primary'),
})} }}

{前缀}.title{{ {样式({
    '弹性':'none','颜色':变量('dsw-alias-state-business-primary'),
    '字号':f'14{像素}','字重':500,'行高':f'24{像素}',
})} }}

{前缀}.separator{{ {样式({
    '弹性':'none','宽度':f'2{像素}','高度':f'2{像素}',
    '外边距':f'0 8{像素}','边框圆角':'50%','角形状':'round',
    '背景':变量('dsw-alias-state-business-primary'),
})} }}

{前缀}.summary,{前缀}.error{{ {样式({
    '弹性':1,'最小宽度':0,'溢出':'hidden',
    '颜色':变量('dsw-alias-label-secondary'),
    '字号':f'13{像素}','行高':f'24{像素}',
    '文本溢出':'ellipsis','空白':'nowrap',
})} }}

{前缀}.error{{ {样式({
    '颜色':变量('dsw-alias-state-error-primary'),
})} }}

{前缀}.status{{ {样式({
    '弹性':'none','左外边距':f'8{像素}',
    '颜色':变量('dsw-alias-label-caption'),
    '字号':f'12{像素}','行高':f'24{像素}',
})} }}

{前缀}.card[data-cordis-status='awaiting-approval'] .status,
{前缀}.card[data-cordis-status='client-pending'] .status{{ {样式({
    '颜色':变量('dsw-alias-state-warn-label'),
})} }}

{前缀}.card[data-cordis-status='running'] .status{{ {样式({
    '颜色':变量('dsw-alias-state-success-primary'),
})} }}

{前缀}.card[data-cordis-status='failed'] .status{{ {样式({
    '颜色':变量('dsw-alias-state-error-primary'),
})} }}

{前缀}.inspect{{ {样式({
    '显示':'inline-flex','交叉轴对齐':'center','主轴对齐':'center',
    '宽度':f'24{像素}','高度':f'24{像素}','左外边距':f'4{像素}',
    '内边距':0,'边框':'none','边框圆角':f'999{像素}','角形状':'round',
    '背景':'transparent','颜色':变量('dsw-alias-label-tertiary'),
    '光标':'pointer','不透明度':0,
})} }}

{前缀}.card:hover .inspect,
{前缀}.inspect:focus-visible{{ {样式({
    '不透明度':1,
})} }}

{前缀}.inspect:hover{{ {样式({
    '背景':变量('dsw-alias-interactive-bg-hover'),
})} }}

{前缀}.message{{ {样式({
    '内边距':f'8{像素} 12{像素}','边框圆角':f'8{像素}',
    '背景':变量('dsw-alias-button-ghost-active-fill'),
    '颜色':变量('dsw-alias-label-tertiary'),
    '字号':f'12{像素}','行高':f'18{像素}',
})} }}

{前缀}.business{{ {样式({
    '最小宽度':0,'溢出':'hidden',
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l4)',
    '边框圆角':f'12{像素}','背景':变量('dsw-alias-bg-base'),
})} }}

{前缀}.output{{ {样式({
    '外边距':0,'内边距':f'10{像素} 12{像素}','溢出':'auto',
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l4)',
    '边框圆角':f'8{像素}',
    '背景':变量('dsw-alias-markdown-code-block'),
    '颜色':变量('dsw-alias-label-secondary'),
    '字体':变量('dsw-font-markdown-code-block-small'),
    '空白':'pre-wrap','溢出换行':'anywhere',
})} }}

{前缀}.business .output{{ {样式({
    '边框':'none','边框圆角':0,
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'Cordis运行卡样式',
}]
