'工具详情的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素,字号倍

__all__=['样式模块','所有样式']

样式模块='dsh-tool-details'
前缀=f'[data-dsh-css="{样式模块}"]'

# 详情卡的列表、字段和折叠组，整段交给页面
样式文本=f'''
{前缀}.root{{ {样式({
    '外边距':f'4{像素} 0 4{像素} 4{像素}',
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l1)',
    '边框圆角':变量('dsw-radius-lg'),
    '背景':变量('dsw-alias-markdown-code-block'),
    '颜色':变量('dsw-alias-label-secondary'),
    '字体':变量('dsw-font-xs-13'),
    '溢出':'hidden',
})} }}

{前缀}.list{{ {样式({
    '列表样式':'none','外边距':0,'内边距':0,
    '最大高度':f'320{像素}','垂直溢出':'auto',
})} }}

{前缀}.item,{前缀}.empty{{ {样式({
    '外边距':0,'内边距':f'10{像素} 14{像素}',
})} }}

{前缀}.item + .item{{ {样式({
    '上边框':f'0.5{像素} solid var(--dsw-alias-border-l2)',
})} }}

{前缀}.root[data-inspect]:not([data-caption]) > .list > .item,{前缀}.root[data-inspect]:not([data-caption]) .empty,{前缀}.root[data-inspect] .caption{{ {样式({
    '行结束内边距':f'88{像素}',
})} }}

{前缀}.caption{{ {样式({
    '内边距':f'10{像素} 14{像素} 6{像素}',
    '颜色':变量('dsw-alias-label-caption'),
    '字号':f'12{像素}',
})} }}

{前缀}.heading{{ {样式({
    '显示':'flex','交叉轴对齐':'baseline','间距':f'8{像素}','弹性换行':'wrap',
})} }}

{前缀}.text{{ {样式({
    '弹性':1,'最小宽度':0,'空白':'pre-wrap','溢出换行':'anywhere',
})} }}

{前缀}.status{{ {样式({
    '弹性':'none','自身交叉轴对齐':'flex-start',
    '显示':'inline-flex','交叉轴对齐':'center','主轴对齐':'center',
    '宽度':f'14{像素}','高度':f'18{像素}',
    '字号':f'16{像素}','行高':f'18{像素}',
})} }}

{前缀}.pending{{ {样式({
    '盒模型':'border-box','宽度':f'10{像素}','高度':f'10{像素}',
    '边框':f'1{像素} solid var(--dsw-alias-label-tertiary)',
    '边框圆角':f'2{像素}',
})} }}

{前缀}.heading:has(.statusText) .text{{ {样式({
    '弹性基准':f'12{字号倍}',
})} }}

{前缀}.statusText{{ {样式({
    '行起始外边距':'auto',
    '颜色':变量('dsw-alias-label-caption'),
    '字号':f'12{像素}','空白':'nowrap',
})} }}

{前缀}.previous,{前缀}.unchanged{{ {样式({
    '颜色':变量('dsw-alias-label-tertiary'),
})} }}

{前缀}.item[data-change='added'] .status{{ {样式({
    '颜色':变量('dsw-alias-state-success-primary'),
})} }}

{前缀}.item[data-change='removed'] .status{{ {样式({
    '颜色':变量('dsw-alias-state-error-primary'),
})} }}

{前缀}.item[data-change='removed'] .text{{ {样式({
    '颜色':变量('dsw-alias-label-tertiary'),
    '文本装饰':'line-through',
})} }}

{前缀}.unchanged{{ {样式({
    '上边框':f'0.5{像素} solid var(--dsw-alias-border-l2)',
})} }}

{前缀}.unchanged summary{{ {样式({
    '显示':'flex','交叉轴对齐':'center','间距':f'6{像素}',
    '内边距':f'9{像素} 14{像素}','列表样式':'none','光标':'pointer',
})} }}

{前缀}.unchanged summary::-webkit-details-marker{{ {样式({
    '显示':'none',
})} }}

{前缀}.unchanged[open] summary svg{{ {样式({
    '变换':'rotate(90deg)',
})} }}

{前缀}.fields{{ {样式({
    '外边距':0,
})} }}

{前缀}.heading + .fields{{ {样式({
    '上外边距':f'6{像素}',
})} }}

{前缀}.field{{ {样式({
    '显示':'grid',
    '网格列模板':f'5.5{字号倍} minmax(0, 1fr)',
    '间距':f'12{像素}',
})} }}

{前缀}.field + .field{{ {样式({
    '上外边距':f'4{像素}',
})} }}

{前缀}.field dt{{ {样式({
    '颜色':变量('dsw-alias-label-caption'),
})} }}

{前缀}.field dd{{ {样式({
    '外边距':0,'空白':'pre-wrap','溢出换行':'anywhere',
})} }}

{前缀}.badge{{ {样式({
    '弹性':'none','显示':'inline-flex','交叉轴对齐':'center','间距':f'5{像素}',
    '颜色':变量('dsw-alias-label-caption'),
    '字号':f'12{像素}',
})} }}

{前缀}.badge::before{{ {样式({
    '内容':"''",'宽度':f'5{像素}','高度':f'5{像素}',
    '边框圆角':'50%','角形状':'round','背景':'currentColor',
})} }}

{前缀}.badge[data-tone='info']{{ {样式({
    '颜色':变量('dsw-alias-state-business-primary'),
})} }}

{前缀}.badge[data-tone='success']{{ {样式({
    '颜色':变量('dsw-alias-state-success-primary'),
})} }}

{前缀}.badge[data-tone='warning']{{ {样式({
    '颜色':变量('dsw-alias-state-warn-primary'),
})} }}

{前缀}.badge[data-tone='error']{{ {样式({
    '颜色':变量('dsw-alias-state-error-primary'),
})} }}

{前缀}.subtitle{{ {样式({
    '上外边距':f'3{像素}',
    '颜色':变量('dsw-alias-label-tertiary'),
    '字号':f'12{像素}','溢出换行':'anywhere',
})} }}

{前缀}.description{{ {样式({
    '外边距':f'6{像素} 0',
    '颜色':变量('dsw-alias-label-caption'),
    '空白':'pre-wrap','溢出换行':'anywhere',
})} }}

{前缀}.lines{{ {样式({
    '外边距':f'6{像素} 0 0','行起始内边距':f'18{像素}',
    '空白':'pre-wrap','溢出换行':'anywhere',
})} }}

{前缀}.lines li + li{{ {样式({
    '上外边距':f'4{像素}',
})} }}

{前缀}.group{{ {样式({
    '上外边距':f'8{像素}',
    '上边框':f'0.5{像素} solid var(--dsw-alias-border-l2)',
})} }}

{前缀}.group > summary{{ {样式({
    '显示':'flex','交叉轴对齐':'center','间距':f'6{像素}',
    '内边距':f'8{像素} 0 0',
    '颜色':变量('dsw-alias-label-caption'),
    '列表样式':'none','光标':'pointer','溢出换行':'anywhere',
})} }}

{前缀}.group > summary::-webkit-details-marker{{ {样式({
    '显示':'none',
})} }}

{前缀}.group[open] > summary svg{{ {样式({
    '变换':'rotate(90deg)',
})} }}

{前缀}.group > summary svg{{ {样式({
    '弹性':'none',
})} }}

{前缀}.group .list{{ {样式({
    '最大高度':'none','溢出':'visible',
})} }}

{前缀}.group .item{{ {样式({
    '内边距':f'9{像素} 0 2{像素} 20{像素}',
})} }}

{前缀}.prose,{前缀}.code{{ {样式({
    '最大宽度':'100%','字号':f'13{像素}',
})} }}

{前缀}.prose{{ {样式({
    '上外边距':f'8{像素}',
})} }}

{前缀}.root .item > .code{{ {样式({
    '外边距':f'8{像素} 0 0','最大高度':f'240{像素}','溢出':'auto',
})} }}

{前缀}.root .item:has(> .code:only-child){{ {样式({
    '内边距':0,
})} }}

{前缀}.root .item > .code:only-child{{ {样式({
    '外边距':0,
})} }}

{前缀}.root .group .item:has(> .code:only-child){{ {样式({
    '内边距':f'4{像素} 0 0 20{像素}',
})} }}

{前缀}.path{{ {样式({
    '弹性':1,'最小宽度':0,'内边距':0,'边框':'none','背景':'none',
    '颜色':'inherit','字体':'inherit','文本对齐':'start',
    '溢出换行':'anywhere','光标':'pointer',
})} }}

{前缀}.path:hover{{ {样式({
    '文本装饰':'underline',
})} }}

{前缀}.path:focus-visible{{ {样式({
    '轮廓':'var(--dsw-focus-ring-width) solid var(--dsw-focus-ring-color, var(--dsw-alias-state-business-primary))',
    '轮廓偏移':f'3{像素}',
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'dsh-tool-details',
}]
