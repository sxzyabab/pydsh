'日程创建卡的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素,毫秒

__all__=['样式模块','所有样式']

样式模块='schedule-create-card'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.card{{ {样式({
    变量('card-fill'):'var(--dsw-static-neutral-50)',
    变量('card-hover'):'var(--dsw-static-neutral-100)',
    '定位':'relative','盒模型':'border-box',
    '显示':'flex','弹性方向':'column','间距':f'6{像素}',
    '宽度':'100%','内边距':f'8{像素} 10{像素}','溢出':'hidden',
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l1)',
    '边框圆角':变量('dsw-radius-lg'),
    '背景':'var(--card-fill)',
    '颜色':变量('dsw-alias-label-primary'),
    '过渡':f'background-color {120*毫秒} ease',
})} }}

:global(body[data-ds-dark-theme]) {前缀}.card{{ {样式({
    变量('card-fill'):'var(--dsw-static-neutral-850)',
    变量('card-hover'):'var(--dsw-static-neutral-800)',
})} }}

{前缀}.card:has(.cardOpen):hover{{ {样式({'背景':'var(--card-hover)'})} }}

{前缀}.cardOpen{{ {样式({
    '定位':'absolute','层叠顺序':1,'内嵌':0,'宽度':'100%',
    '内边距':0,'边框':0,'边框圆角':'inherit',
    '背景':'transparent','光标':'pointer',
})} }}

{前缀}.cardOpen:focus-visible{{ {样式({
    '轮廓':'none',
    '盒阴影':'inset 0 0 0 2px var(--dsw-focus-ring-color, var(--dsw-alias-state-business-primary))',
})} }}

{前缀}.row{{ {样式({
    '定位':'relative','层叠顺序':2,'显示':'flex','交叉轴对齐':'center',
    '间距':f'10{像素}','最小宽度':'0','最小高度':f'44{像素}',
    '指针事件':'none',
})} }}

{前缀}.leading{{ {样式({
    '显示':'grid','弹性':'none','项目简写对齐':'center','盒模型':'border-box',
    '宽度':f'40{像素}','高度':f'40{像素}',
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l1)',
    '边框圆角':f'10{像素}',
    '背景':'color-mix(in srgb, var(--dsw-static-neutral-00) 50%, transparent)',
    '颜色':变量('dsw-alias-label-secondary'),
})} }}

:global(body[data-ds-dark-theme]) {前缀}.leading{{ {样式({
    '背景':'color-mix(in srgb, var(--dsw-static-neutral-00) 5%, transparent)',
})} }}

{前缀}.leading svg{{ {样式({'弹性':'none'})} }}

{前缀}.body{{ {样式({
    '显示':'flex','弹性':'1 1 auto','弹性方向':'column',
    '间距':f'2{像素}','最小宽度':'0',
})} }}

{前缀}.title{{ {样式({
    '溢出':'hidden','字号':f'13{像素}','行高':f'20{像素}','字重':'500',
    '文本溢出':'ellipsis','空白':'nowrap',
})} }}

{前缀}.frequency{{ {样式({
    '溢出':'hidden','颜色':变量('dsw-alias-label-tertiary'),
    '字号':f'10{像素}','行高':f'16{像素}',
    '文本溢出':'ellipsis','空白':'nowrap',
})} }}

{前缀}.status{{ {样式({
    '溢出':'hidden','颜色':变量('dsw-alias-label-tertiary'),
    '字号':f'12{像素}','行高':f'20{像素}',
    '文本溢出':'ellipsis','空白':'nowrap',
})} }}

{前缀}.openButton{{ {样式({'弹性':'none','指针事件':'auto'})} }}

{前缀}.fallback{{ {样式({
    '定位':'relative','层叠顺序':2,'外边距':0,'溢出':'hidden',
    '颜色':变量('dsw-alias-label-tertiary'),
    '字号':f'11{像素}','行高':f'16{像素}',
    '空白':'pre-wrap','溢出换行':'anywhere',
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'日程创建卡样式',
}]
