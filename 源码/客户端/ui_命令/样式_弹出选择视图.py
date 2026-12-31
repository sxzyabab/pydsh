'弹出选择视图的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='popup-select'
前缀=f'[data-dsh-css="{样式模块}"]'

#popupSelect 与共享菜单同一套紧凑半透明卡片
样式文本=f'''
/* 叠加锚点是撰写卡顶沿的零高度条；卡片自己按 CSS 锚点浮在它上沿。高度上限设计 320px */
{前缀}.card{{ {样式({
    '盒模型':'border-box','层叠顺序':100,'内边距':f'4{像素}',
    '显示':'flex','弹性方向':'column',
    '最大高度':f'320{像素}','溢出':'hidden',
    '边框圆角':变量('dsw-radius-lg'),
    '背景':变量('dsw-specific-menu'),
    '背景滤镜':变量('dsw-menu-backdrop-filter'),
    变量('dsh-scrollbar-thumb'):'var(--dsw-alias-scrollbar-bg-l2)',
    变量('dsh-scrollbar-thumb-hover'):'var(--dsw-alias-scrollbar-hover-l2)',
    '边框':0,
    变量('dsw-elevation-stroke-color'):'var(--dsw-alias-border-l1)',
    '盒阴影':变量('dsw-elevation-prominent'),
    '轮廓':'none',
})} }}

{前缀}.viewport{{ {样式({
    '显示':'flex','弹性方向':'column','最小高度':0,'垂直溢出':'auto',
})} }}

{前缀}.row{{ {样式({
    '显示':'flex','交叉轴对齐':'center','间距':f'6{像素}',
    '内边距':f'5{像素} 7{像素}',
    '边框圆角':变量('dsw-radius-md'),
    '光标':'pointer','字号':f'12{像素}',
    '颜色':变量('dsw-alias-label-primary'),
})} }}

{前缀}.rowActive{{ {样式({
    '背景':变量('dsw-alias-interactive-bg-hover'),
})} }}

{前缀}.label{{ {样式({
    '显示':'flex','交叉轴对齐':'baseline','间距':f'4{像素}',
    '弹性':'0 1 auto','最小宽度':0,
})} }}

{前缀}.labelText{{ {样式({
    '最小宽度':0,'空白':'nowrap','溢出':'hidden','文本溢出':'ellipsis',
})} }}

{前缀}.badge{{ {样式({
    '弹性':'none','自身交叉轴对齐':'flex-start',
    '上外边距':f'-1{像素}',
    '颜色':变量('dsw-alias-label-tertiary'),
    '字号':f'8{像素}','行高':f'10{像素}','字重':600,
    '字间距':f'0.2{像素}',
})} }}

{前缀}.detail{{ {样式({
    '弹性':1,'最小宽度':0,'字号':f'11{像素}',
    '颜色':变量('dsw-alias-label-tertiary'),
    '空白':'nowrap','溢出':'hidden','文本溢出':'ellipsis',
})} }}

{前缀}.check{{ {样式({
    '显示':'inline-flex','弹性':'none','左外边距':'auto',
    '颜色':变量('dsw-alias-label-primary'),
})} }}

{前缀}.check svg{{ {样式({
    '宽度':f'14{像素}','高度':f'14{像素}',
})} }}

{前缀}.status{{ {样式({
    '内边距':f'7{像素} 8{像素}','字号':f'12{像素}',
    '颜色':变量('dsw-alias-label-tertiary'),
})} }}

{前缀}.search{{ {样式({
    '外边距':f'2{像素} 2{像素} 3{像素}','内边距':f'5{像素} 7{像素}',
    '边框':f'0.5{像素} solid transparent',
    '边框圆角':变量('dsw-radius-md'),
    '背景':'transparent','字号':f'12{像素}',
    '颜色':变量('dsw-alias-label-primary'),
    '轮廓':'none',
})} }}

{前缀}.error{{ {样式({
    '显示':'flex','交叉轴对齐':'center','间距':f'6{像素}',
    '内边距':f'5{像素} 7{像素}','字号':f'11{像素}',
    '颜色':变量('dsw-alias-state-error-primary'),
})} }}

{前缀}.errorText{{ {样式({
    '弹性':1,'溢出':'hidden','文本溢出':'ellipsis',
})} }}

{前缀}.retry{{ {样式({
    '内边距':f'2{像素} 7{像素}',
    '边框':f'0.5{像素} solid var(--dsw-alias-border-inverted)',
    '边框圆角':变量('dsw-radius-sm'),
    '背景':'transparent','字号':f'11{像素}',
    '颜色':变量('dsw-alias-label-primary'),
    '光标':'pointer',
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'弹出选择视图样式',
}]
