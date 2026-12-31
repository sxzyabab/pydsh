'队列停靠的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='queue-dock'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.dock{{ {样式({
    '盒模型':'border-box','弹性':'none',
    '宽度':'calc(100% - var(--dsh-composer-side-clearance) - var(--dsh-composer-side-clearance) - var(--dsh-composer-dock-inset) - var(--dsh-composer-dock-inset))',
    '最大宽度':'calc(var(--dsh-composer-card-max-width) - var(--dsh-composer-dock-inset) - var(--dsh-composer-dock-inset))',
    '外边距':'0 auto calc(0px - var(--dsh-composer-stack-gap) - 3px)',
    '内边距':'0 var(--dsh-composer-dock-inset)',
})} }}

{前缀}.panel{{ {样式({
    '定位':'relative','溢出':'hidden','宽度':'100%',
    '内边距':f'2{像素} 0','边框圆角':f'12{像素} 12{像素} 0 0',
    '背景':变量('dsw-specific-tip'),
    变量('dsh-scrollbar-thumb'):'var(--dsw-alias-scrollbar-bg-l2)',
    变量('dsh-scrollbar-thumb-hover'):'var(--dsw-alias-scrollbar-hover-l2)',
})} }}

{前缀}.panel::after{{ {样式({
    '定位':'absolute','内嵌':0,
    '边框':f'1{像素} solid var(--dsw-alias-border-l1)',
    '下边框':'none','边框圆角':'inherit',
    '内容':"''",'指针事件':'none',
})} }}

{前缀}.header{{ {样式({
    '盒模型':'border-box','显示':'flex','交叉轴对齐':'center','间距':f'10{像素}',
    '宽度':'100%','高度':f'36{像素}','内边距':f'4{像素} 12{像素}',
    '边框':'none','边框圆角':f'8{像素}','背景':'transparent',
    '颜色':变量('dsw-alias-label-primary'),
    '文本对齐':'left','光标':'pointer',
})} }}

{前缀}.header:focus-visible{{ {样式({
    '轮廓':f'2{像素} solid var(--dsw-alias-label-tertiary)',
    '轮廓偏移':f'-2{像素}',
})} }}

{前缀}.header:disabled{{ {样式({'光标':'default'})} }}

{前缀}.lead{{ {样式({
    '显示':'grid','弹性':'none','项目简写对齐':'center',
    '颜色':变量('dsw-alias-label-tertiary'),
})} }}

{前缀}.count{{ {样式({
    '弹性':'1 1 auto','最小宽度':0,
    '字体族':'Inter, var(--dsw-font-family)',
    '字号':f'13{像素}','字重':500,'行高':f'24{像素}',
})} }}

{前缀}.chevron{{ {样式({
    '显示':'grid','弹性':'none','项目简写对齐':'center',
    '宽度':f'14{像素}','高度':f'14{像素}',
    '颜色':变量('dsw-alias-label-tertiary'),
})} }}

{前缀}.list{{ {样式({
    '最大高度':f'180{像素}','垂直溢出':'auto',
    '外边距':0,'内边距':0,'列表样式':'none',
})} }}

{前缀}.row{{ {样式({
    '盒模型':'border-box','显示':'flex','交叉轴对齐':'center','间距':f'10{像素}',
    '宽度':'100%','高度':f'36{像素}',
    '内边距':f'4{像素} 5{像素} 4{像素} 12{像素}','边框圆角':f'8{像素}',
})} }}

{前缀}.row + {前缀}.row{{ {样式({
    '盒阴影':'inset 0 1px 0 var(--dsw-alias-border-l1)',
})} }}

{前缀}.preview,{前缀}.editor{{ {样式({
    '弹性':'1 1 auto','最小宽度':0,
    '字体':变量('dsw-font-xs-13'),
    '字体族':'Inter, var(--dsw-font-family)',
})} }}

{前缀}.preview{{ {样式({
    '溢出':'hidden','颜色':变量('dsw-alias-label-primary-dimmed'),
    '文本溢出':'ellipsis','空白':'nowrap','断词':'break-word',
})} }}

{前缀}.editor{{ {样式({
    '盒模型':'border-box','高度':f'28{像素}','内边距':f'0 8{像素}',
    '边框':f'1{像素} solid var(--dsw-alias-border-l2)',
    '边框圆角':f'6{像素}','轮廓':'none',
    '背景':变量('dsw-alias-bg-base'),
    '颜色':变量('dsw-alias-label-primary'),
})} }}

{前缀}.editor:focus{{ {样式({
    '边框颜色':变量('dsw-alias-state-business-primary'),
})} }}

{前缀}.actions{{ {样式({
    '显示':'flex','弹性':'none','交叉轴对齐':'center','间距':f'10{像素}',
})} }}

{前缀}.action{{ {样式({
    '显示':'grid','弹性':'none','项目简写对齐':'center',
    '宽度':f'28{像素}','高度':f'28{像素}','内边距':0,
    '边框':'none','边框圆角':f'999{像素}','角形状':'round','背景':'transparent',
    '颜色':变量('dsw-alias-label-tertiary'),'光标':'pointer',
})} }}

{前缀}.action:hover:not(:disabled){{ {样式({
    '背景':变量('dsw-alias-interactive-bg-hover'),
})} }}

{前缀}.action:focus-visible{{ {样式({
    '轮廓':f'2{像素} solid var(--dsw-alias-label-tertiary)',
    '轮廓偏移':f'-2{像素}',
})} }}

{前缀}.action:disabled{{ {样式({
    '光标':'default','不透明度':0.45,
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'队列停靠样式',
}]
