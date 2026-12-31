'计划预览的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素,毫秒

__all__=['样式模块','所有样式']

样式模块='plan-preview'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.cards{{ {样式({
    '显示':'flex','弹性方向':'column','间距':f'10{像素}',
})} }}

{前缀}.card{{ {样式({
    变量('plan-card-fill'):'var(--dsw-static-neutral-50)',
    变量('plan-card-hover'):'var(--dsw-static-neutral-100)',
    '盒模型':'border-box','显示':'flex','交叉轴对齐':'center',
    '间距':f'10{像素}','最小宽度':0,'宽度':'100%','高度':f'60{像素}',
    '内边距':f'8{像素} 10{像素}','外边距':0,
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l1)',
    '边框圆角':变量('dsw-radius-lg'),
    '背景':'var(--plan-card-fill)',
    '颜色':变量('dsw-alias-label-primary'),
    '字体':'inherit','文本对齐':'left','光标':'pointer',
    '过渡':f'background-color {120*毫秒} ease',
})} }}

:global(body[data-ds-dark-theme]) {前缀}.card{{ {样式({
    变量('plan-card-fill'):'var(--dsw-static-neutral-850)',
    变量('plan-card-hover'):'var(--dsw-static-neutral-800)',
})} }}

{前缀}.card:hover{{ {样式({'背景':'var(--plan-card-hover)'})} }}

{前缀}.card:focus-visible{{ {样式({
    '轮廓':'var(--dsw-focus-ring-width) solid var(--dsw-focus-ring-color, var(--dsw-alias-state-business-primary))',
    '轮廓偏移':f'3{像素}',
})} }}

{前缀}.cardIcon{{ {样式({
    '盒模型':'border-box','弹性':'none','显示':'grid',
    '项目简写对齐':'center','宽度':f'40{像素}','高度':f'40{像素}',
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l1)',
    '边框圆角':f'10{像素}',
    '背景':'color-mix(in srgb, var(--dsw-static-neutral-00) 50%, transparent)',
})} }}

:global(body[data-ds-dark-theme]) {前缀}.cardIcon{{ {样式({
    '背景':'color-mix(in srgb, var(--dsw-static-neutral-00) 5%, transparent)',
})} }}

{前缀}.cardDetails{{ {样式({
    '显示':'flex','弹性':1,'弹性方向':'column',
    '间距':f'2{像素}','最小宽度':0,
})} }}

{前缀}.cardTitle{{ {样式({
    '溢出':'hidden','文本溢出':'ellipsis','空白':'nowrap',
    '字号':f'13{像素}','字重':500,'行高':f'20{像素}',
})} }}

{前缀}.cardDescription{{ {样式({
    '溢出':'hidden','文本溢出':'ellipsis','空白':'nowrap',
    '颜色':变量('dsw-alias-label-tertiary'),
    '字号':f'10{像素}','行高':f'16{像素}',
})} }}

{前缀}.cardOpen{{ {样式({
    '盒模型':'border-box','显示':'inline-flex','弹性':'none',
    '交叉轴对齐':'center','高度':f'28{像素}','内边距':f'4{像素} 8{像素}',
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l3)',
    '边框圆角':变量('dsw-radius-sm'),
    '背景':变量('dsw-alias-button-floating-fill'),
    '字号':f'12{像素}','行高':f'18{像素}',
})} }}

{前缀}.reviewLink{{ {样式({
    '显示':'inline-flex','交叉轴对齐':'center','间距':f'4{像素}',
    '内边距':0,'边框':0,'背景':'transparent',
    '颜色':变量('dsw-alias-label-secondary'),
    '字体':'inherit','光标':'pointer',
})} }}

{前缀}.reviewLink:hover{{ {样式({'颜色':变量('dsw-alias-label-primary')})} }}

{前缀}.reviewLink:focus-visible{{ {样式({
    '轮廓':'var(--dsw-focus-ring-width) solid var(--dsw-focus-ring-color, var(--dsw-alias-state-business-primary))',
    '轮廓偏移':f'3{像素}',
})} }}

{前缀}.preview{{ {样式({
    '定位':'relative','高度':'100%','溢出':'auto',
    '内边距':f'20{像素} 24{像素} 40{像素}','盒模型':'border-box',
})} }}

{前缀}.document{{ {样式({
    '颜色':变量('dsw-alias-label-primary'),
    '字号':f'14{像素}','行高':1.75,'溢出换行':'anywhere',
})} }}

{前缀}.message{{ {样式({
    '内边距':f'24{像素}',
    '颜色':变量('dsw-alias-label-secondary'),
    '字号':f'14{像素}',
})} }}

{前缀}.titleIcon{{ {样式({'弹性':'none'})} }}

@media (max-width: 767px){{
    {前缀}.preview{{ {样式({'内边距':f'16{像素} 18{像素} 32{像素}'})} }}
}}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'dsh-plan-preview',
}]
