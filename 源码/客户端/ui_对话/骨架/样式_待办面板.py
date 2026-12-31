'待办面板的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='todo-panel'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.root{{ {样式({
    '盒模型':'border-box','弹性':'none','溢出':'hidden','外边距':'0 auto',
    '宽度':'calc(100% - var(--dsh-composer-side-clearance) - var(--dsh-composer-side-clearance) - var(--dsh-composer-dock-inset) - var(--dsh-composer-dock-inset) - var(--dsh-composer-dock-inset) - var(--dsh-composer-dock-inset))',
    '最大宽度':'calc(var(--dsh-composer-card-max-width) - var(--dsh-composer-dock-inset) - var(--dsh-composer-dock-inset) - var(--dsh-composer-dock-inset) - var(--dsh-composer-dock-inset))',
    '边框':0,
    变量('dsw-elevation-stroke-color'):'var(--dsw-alias-border-l1)',
    '边框圆角':变量('dsw-radius-lg'),
    '背景':变量('dsw-specific-menu'),
    '背景滤镜':变量('dsw-menu-backdrop-filter'),
    '盒阴影':变量('dsw-elevation-panel'),
    变量('dsh-scrollbar-thumb'):'var(--dsw-alias-scrollbar-bg-l2)',
    变量('dsh-scrollbar-thumb-hover'):'var(--dsw-alias-scrollbar-hover-l2)',
})} }}

{前缀}.body{{ {样式({
    '显示':'flex','弹性方向':'column','间距':f'8{像素}',
    '内边距':f'6{像素} 12{像素}',
})} }}

{前缀}.header{{ {样式({
    '显示':'flex','交叉轴对齐':'center','间距':f'10{像素}',
    '宽度':'100%','内边距':0,'边框':'none','背景':'transparent',
    '文本对齐':'left','光标':'pointer',
})} }}

{前缀}.lead{{ {样式({
    '显示':'grid','弹性':'none','项目简写对齐':'center',
    '颜色':变量('dsw-alias-label-tertiary'),
})} }}

{前缀}.title{{ {样式({
    '弹性':'none','字号':f'13{像素}','行高':f'24{像素}','字重':500,
    '颜色':变量('dsw-alias-label-primary'),
})} }}

{前缀}.progress{{ {样式({
    '弹性':'1 1 auto','最小宽度':0,'溢出':'hidden',
    '字号':f'13{像素}','行高':f'20{像素}','字重':400,
    '颜色':变量('dsw-alias-label-tertiary'),
    '文本溢出':'ellipsis','空白':'nowrap',
})} }}

{前缀}.chevron{{ {样式({
    '显示':'grid','弹性':'none','项目简写对齐':'center',
    '颜色':变量('dsw-alias-label-tertiary'),
})} }}

{前缀}.list{{ {样式({
    '显示':'flex','弹性方向':'column','间距':f'8{像素}',
    '外边距':0,'内边距':0,'列表样式':'none',
    '最大高度':f'180{像素}','垂直溢出':'auto',
})} }}

{前缀}.item{{ {样式({
    '显示':'flex','交叉轴对齐':'center','间距':f'10{像素}','最小宽度':0,
    '字号':f'13{像素}','行高':f'20{像素}',
    '颜色':变量('dsw-alias-label-secondary'),
})} }}

{前缀}.glyph{{ {样式({
    '显示':'grid','弹性':'none','项目简写对齐':'center',
    '宽度':f'16{像素}','高度':f'16{像素}',
})} }}

{前缀}.content{{ {样式({
    '最小宽度':0,'溢出':'hidden','文本溢出':'ellipsis','空白':'nowrap',
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'待办面板样式',
}]
