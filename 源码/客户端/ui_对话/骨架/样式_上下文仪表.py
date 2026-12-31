'上下文仪表的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='context-meter'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.root{{ {样式({'显示':'inline-flex','弹性':'none'})} }}

{前缀}.trigger{{ {样式({
    '显示':'inline-flex','交叉轴对齐':'center','间距':f'6{像素}','弹性':'none',
    '内边距':f'1{像素} 8{像素}','边框':'none',
    '边框圆角':变量('dsw-radius-sm'),
    '背景':'transparent','颜色':变量('dsw-alias-label-tertiary'),
    '字体族':'inherit',
    '字号':'var(--dsh-content-font-size-secondary, 13px)',
    '数字变体':'tabular-nums',
    '行高':'calc(20px + var(--dsh-content-font-delta-secondary, 0px))',
    '空白':'nowrap','光标':'pointer',
})} }}

{前缀}.trigger:hover,{前缀}.trigger[aria-expanded='true']{{ {样式({
    '背景':变量('dsw-alias-interactive-bg-hover'),
    '颜色':变量('dsw-alias-label-secondary'),
})} }}

{前缀}.track{{ {样式({
    '填充':'none','描边':变量('dsw-alias-border-l3'),'描边宽度':2,
})} }}

{前缀}.fill{{ {样式({
    '填充':'none','描边':变量('dsw-alias-label-tertiary'),
    '描边宽度':2,'描边线帽':'round',
})} }}

{前缀}.panel{{ {样式({
    '定位':'fixed','层叠顺序':1100,'盒模型':'border-box',
    '宽度':f'min(264{像素}, calc(100vw - 24{像素}))',
    '内边距':f'12{像素}','边框':0,
    '边框圆角':变量('dsw-radius-lg'),
    '背景':变量('dsw-specific-menu'),
    '背景滤镜':变量('dsw-menu-backdrop-filter'),
    变量('dsw-elevation-stroke-color'):'var(--dsw-alias-border-l1)',
    '盒阴影':变量('dsw-elevation-prominent'),
    '字号':f'12{像素}','行高':f'20{像素}',
    '颜色':变量('dsw-alias-label-secondary'),'光标':'default',
})} }}

{前缀}.header{{ {样式({
    '显示':'flex','交叉轴对齐':'center','间距':f'6{像素}',
})} }}

{前缀}.figures{{ {样式({
    '左外边距':'auto','字重':500,'数字变体':'tabular-nums',
    '颜色':变量('dsw-alias-label-primary'),
})} }}

{前缀}.percent{{ {样式({
    '字重':500,'颜色':变量('dsw-alias-label-primary'),
})} }}

{前缀}.headline{{ {样式({'颜色':变量('dsw-alias-label-tertiary')})} }}

{前缀}.headline:empty{{ {样式({'显示':'none'})} }}

{前缀}.bar{{ {样式({
    '显示':'flex','间距':f'1{像素}','外边距':f'10{像素} 0 12{像素}',
    '高度':f'4{像素}','边框圆角':f'999{像素}','角形状':'round',
    '背景':变量('dsw-alias-interactive-bg-hover'),'溢出':'hidden',
})} }}

{前缀}.segment{{ {样式({
    '弹性':'none','最小宽度':f'2{像素}','高度':'100%',
    '边框圆角':f'1{像素}',
    '背景':'var(--meter-tint, var(--dsw-alias-label-tertiary))',
})} }}

{前缀}.swatch{{ {样式({
    '显示':'inline-block','右外边距':f'6{像素}',
    '宽度':f'8{像素}','高度':f'8{像素}','边框圆角':f'2{像素}',
    '背景':'var(--meter-tint)','垂直对齐':'baseline',
})} }}

{前缀}.colorSystem{{ {样式({
    变量('meter-tint'):'var(--dsw-static-neutral-bluish-400)',
})} }}

{前缀}.colorTools{{ {样式({
    变量('meter-tint'):'rgb(167, 139, 250)',
})} }}

{前缀}.colorMessages{{ {样式({
    变量('meter-tint'):'var(--dsw-static-blue-450)',
})} }}

{前缀}.rows{{ {样式({'外边距':f'6{像素} 0 0'})} }}

{前缀}.row{{ {样式({
    '显示':'flex','交叉轴对齐':'center','主轴对齐':'space-between',
    '间距':f'12{像素}','内边距':f'2{像素} 0',
})} }}

{前缀}.row dt{{ {样式({'颜色':变量('dsw-alias-label-secondary')})} }}

{前缀}.row dd{{ {样式({
    '外边距':0,'数字变体':'tabular-nums',
    '颜色':变量('dsw-alias-label-primary'),
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'上下文仪表样式',
}]
