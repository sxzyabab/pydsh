'Cordis 面板的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='ui-cordis-panel'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.layer{{ {样式({
    '定位':'relative','弹性':'none','显示':'flex','交叉轴对齐':'center',
    '宽度':'100%','高度':f'42{像素}','外边距':f'8{像素} 0 0',
})} }}

{前缀}.footerButtons{{ {样式({
    '显示':'flex','交叉轴对齐':'center','宽度':'100%',
})} }}

{前缀}.badge{{ {样式({
    '显示':'inline-flex','交叉轴对齐':'center','间距':f'8{像素}',
    '宽度':f'calc(100% + 4{像素})','高度':f'42{像素}',
    '外边距':f'0 -2{像素}','内边距':f'0 10{像素} 0 8{像素}',
    '边框':'none','边框圆角':f'12{像素}','背景':'transparent',
    '颜色':变量('dsw-alias-label-primary'),
    '字体族':'inherit','字号':f'14{像素}','光标':'pointer','溢出':'hidden',
})} }}

{前缀}.badge:hover{{ {样式({
    '背景':变量('dsw-alias-interactive-bg-hover'),
})} }}

{前缀}.badge[data-active]{{ {样式({
    '背景':变量('dsw-alias-interactive-bg-hover'),
})} }}

{前缀}.badgeLabel{{ {样式({
    '最小宽度':0,'溢出':'hidden','文本溢出':'ellipsis','空白':'nowrap',
})} }}

{前缀}.badgeCount{{ {样式({
    '弹性':'none','左外边距':'auto',
    '颜色':变量('dsw-alias-label-tertiary'),
    '字号':f'12{像素}','行高':f'16{像素}',
    '数字变体':'tabular-nums',
})} }}

{前缀}.layer.rail{{ {样式({
    '宽度':f'36{像素}','高度':f'36{像素}','外边距':0,
})} }}

{前缀}.rail .badge{{ {样式({
    '主轴对齐':'center','间距':0,'宽度':f'36{像素}','高度':f'36{像素}',
    '内边距':0,'边框圆角':'50%','角形状':'round',
})} }}

{前缀}.rail .footerButtons{{ {样式({
    '弹性方向':'column','间距':f'2{像素}',
})} }}

{前缀}.panel{{ {样式({
    '定位':'fixed','隔离':'isolate','层叠顺序':30,
    '显示':'flex','弹性方向':'column',
    '宽度':f'420{像素}','最大宽度':f'calc(100vw - 24{像素})',
    '最大高度':'60vh','溢出':'hidden',
    '边框':0,'边框圆角':f'12{像素}',
    变量('dsw-elevation-stroke-color'):'var(--dsw-alias-border-l1)',
    '盒阴影':变量('dsw-elevation-prominent'),
    变量('dsh-scrollbar-thumb'):'var(--dsw-alias-scrollbar-bg-l2)',
    变量('dsh-scrollbar-thumb-hover'):'var(--dsw-alias-scrollbar-hover-l2)',
})} }}

{前缀}.panel::before{{ {样式({
    '定位':'absolute','层叠顺序':-1,'内嵌':0,'边框圆角':'inherit',
    '背景':变量('dsw-specific-menu'),
    '背景滤镜':变量('dsw-menu-backdrop-filter'),
    '内容':"''",'指针事件':'none',
})} }}

{前缀}.header{{ {样式({
    '弹性':'none','显示':'flex','交叉轴对齐':'center',
    '主轴对齐':'space-between','最小高度':f'44{像素}',
    '内边距':f'10{像素} 12{像素}','盒模型':'border-box',
})} }}

{前缀}.body{{ {样式({
    '弹性':1,'最小高度':0,'垂直溢出':'auto',
    '内边距':f'0 12{像素} 12{像素}',
})} }}

{前缀}.title{{ {样式({
    '字号':f'14{像素}','字重':500,'行高':f'20{像素}',
    '颜色':变量('dsw-alias-label-primary'),
})} }}

{前缀}.note,{前缀}.readError{{ {样式({
    '外边距':f'4{像素} 0','字号':f'12{像素}','行高':f'18{像素}',
    '颜色':变量('dsw-alias-label-tertiary'),
})} }}

{前缀}.readError{{ {样式({
    '颜色':变量('dsw-alias-state-error-primary'),
})} }}

{前缀}.group{{ {样式({
    '外边距':f'8{像素} 0','字号':f'11{像素}','字重':500,
    '行高':f'16{像素}','颜色':变量('dsw-alias-label-caption'),
    '文本转换':'uppercase','字间距':'0.04em',
})} }}

{前缀}.rows{{ {样式({
    '显示':'flex','弹性方向':'column','间距':f'8{像素}',
    '外边距':0,'内边距':0,'列表样式':'none',
})} }}

{前缀}.row{{ {样式({
    '显示':'flex','弹性方向':'column','间距':f'8{像素}',
    '内边距':f'14{像素} 12{像素} 10{像素}',
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l4)',
    '边框圆角':f'12{像素}',
})} }}

{前缀}.row[data-cordis-awaiting]{{ {样式({
    '边框颜色':变量('dsw-alias-state-business-primary'),
})} }}

{前缀}.rowHead{{ {样式({
    '显示':'flex','交叉轴对齐':'center','间距':f'8{像素}',
})} }}

{前缀}.rowId{{ {样式({
    '弹性':'none','颜色':变量('dsw-alias-label-tertiary'),
    '字体族':'var(--dsh-font-mono, monospace)',
    '字号':f'11{像素}','行高':f'20{像素}',
})} }}

{前缀}.rowName{{ {样式({
    '弹性':1,'最小宽度':0,'溢出':'hidden',
    '字号':f'13{像素}','字重':500,'行高':f'20{像素}',
    '颜色':变量('dsw-alias-label-primary'),
    '文本溢出':'ellipsis','空白':'nowrap',
})} }}

{前缀}.rowStatus{{ {样式({
    '弹性':'none','显示':'inline-flex','交叉轴对齐':'center',
    '间距':f'4{像素}','高度':f'20{像素}',
    '字号':f'11{像素}','行高':f'20{像素}',
    '颜色':变量('dsw-alias-label-caption'),
})} }}

{前缀}.rowDetail{{ {样式({
    '显示':'flex','交叉轴对齐':'center','间距':f'8{像素}',
    '最小高度':f'28{像素}',
})} }}

{前缀}.versionPicker{{ {样式({
    '显示':'flex','交叉轴对齐':'center','间距':f'8{像素}',
    '颜色':变量('dsw-alias-label-caption'),
    '字号':f'11{像素}','行高':f'18{像素}',
})} }}

{前缀}.versionPicker select{{ {样式({
    '最小宽度':0,'弹性':1,'高度':f'26{像素}',
    '内边距':f'0 8{像素}',
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l3)',
    '边框圆角':f'7{像素}','背景':'transparent',
    '颜色':变量('dsw-alias-label-secondary'),'字体':'inherit',
})} }}

{前缀}.rowPurpose{{ {样式({
    '弹性':1,'最小宽度':0,'溢出':'hidden',
    '字号':f'12{像素}','行高':f'18{像素}',
    '颜色':变量('dsw-alias-label-tertiary'),
    '文本溢出':'ellipsis','空白':'nowrap',
})} }}

{前缀}.rowError{{ {样式({
    '字号':f'12{像素}','行高':f'18{像素}',
    '颜色':变量('dsw-alias-state-error-primary'),
})} }}

{前缀}.rowActions{{ {样式({
    '弹性':'none','显示':'flex','交叉轴对齐':'center',
    '间距':f'10{像素}',
})} }}

{前缀}.transition{{ {样式({
    '显示':'flex','交叉轴对齐':'center','间距':f'8{像素}',
    '最小宽度':0,'颜色':变量('dsw-alias-label-caption'),
    '字号':f'11{像素}','行高':f'18{像素}',
})} }}

{前缀}.transitionActions{{ {样式({
    '显示':'flex','间距':f'6{像素}','左外边距':'auto',
})} }}

{前缀}.transitionActions button{{ {样式({
    '内边距':f'2{像素} 8{像素}',
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l3)',
    '边框圆角':f'999{像素}','角形状':'round','背景':'transparent',
    '颜色':变量('dsw-alias-label-secondary'),
    '字体':'inherit','光标':'pointer',
})} }}

{前缀}.transitionActions button:hover:not(:disabled){{ {样式({
    '背景':变量('dsw-alias-interactive-bg-hover'),
})} }}

{前缀}.transitionActions button:disabled{{ {样式({
    '不透明度':0.4,'光标':'default',
})} }}

{前缀}.activeVersion{{ {样式({
    '颜色':变量('dsw-alias-label-caption'),
    '字号':f'11{像素}','行高':f'16{像素}',
})} }}

{前缀}.actionButton{{ {样式({
    '显示':'inline-flex','交叉轴对齐':'center','主轴对齐':'center',
    '宽度':f'28{像素}','高度':f'28{像素}','内边距':0,
    '边框':'none','边框圆角':f'999{像素}','角形状':'round',
    '背景':'transparent','颜色':变量('dsw-alias-label-tertiary'),
    '光标':'pointer',
})} }}

{前缀}.actionButton:hover:not(:disabled){{ {样式({
    '背景':变量('dsw-alias-interactive-bg-hover'),
    '颜色':变量('dsw-alias-label-secondary'),
})} }}

{前缀}.actionButton:disabled{{ {样式({
    '不透明度':0.4,'光标':'default',
})} }}

{前缀}.doubleCheck{{ {样式({
    '定位':'relative','显示':'inline-block',
    '宽度':f'17{像素}','高度':f'14{像素}',
})} }}

{前缀}.doubleCheck svg{{ {样式({
    '定位':'absolute','上':f'1{像素}',
})} }}

{前缀}.doubleCheck svg:first-child{{ {样式({
    '左':0,'不透明度':0.7,
})} }}

{前缀}.doubleCheck svg:last-child{{ {样式({
    '左':f'5{像素}',
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'Cordis面板样式',
}]
