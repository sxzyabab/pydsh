'日程目录动作菜单的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='schedule-catalog-action'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.root{{ {样式({'定位':'relative','左外边距':f'4{像素}'})} }}

{前缀}.trigger{{ {样式({
    '显示':'inline-flex','弹性':'none','交叉轴对齐':'center','主轴对齐':'center',
    '宽度':f'28{像素}','高度':f'28{像素}','内边距':0,'边框':0,
    '边框圆角':f'28{像素}','背景':'transparent',
    '颜色':变量('dsw-alias-label-tertiary'),'光标':'pointer',
})} }}

{前缀}.trigger:hover,{前缀}.trigger:focus-visible{{ {样式({
    '颜色':变量('dsw-alias-label-secondary'),
    '背景':变量('dsw-alias-interactive-bg-hover'),
})} }}

{前缀}.trigger svg{{ {样式({'弹性':'none'})} }}

{前缀}.menu{{ {样式({
    '定位':'fixed','层叠顺序':100,'盒模型':'border-box',
    '显示':'flex','弹性方向':'column','间距':f'1{像素}',
    '宽度':f'336{像素}',
    '最大宽度':'min(336px, calc(100vw - 32px))',
    '最大高度':'min(420px, calc(100vh - 140px))',
    '外边距':0,'内边距':f'3{像素}','溢出':'auto','列表样式':'none',
    '边框':0,'边框圆角':f'16{像素}',
    '背景':变量('dsw-specific-menu'),
    '背景滤镜':变量('dsw-menu-backdrop-filter'),
    变量('dsh-scrollbar-thumb'):'var(--dsw-alias-scrollbar-bg-l2)',
    变量('dsh-scrollbar-thumb-hover'):'var(--dsw-alias-scrollbar-hover-l2)',
    变量('dsw-elevation-stroke-color'):'var(--dsw-alias-border-l1)',
    '盒阴影':变量('dsw-elevation-prominent'),
})} }}

{前缀}.row{{ {样式({
    '显示':'flex','交叉轴对齐':'start','弹性收缩':0,'间距':f'2{像素}',
    '盒模型':'border-box','宽度':'100%','最小高度':f'48{像素}',
    '内边距':f'10{像素} 12{像素}','边框圆角':f'10{像素}',
    '颜色':变量('dsw-alias-label-primary'),
})} }}

{前缀}.rowTask{{ {样式({'定位':'relative'})} }}

{前缀}.rowTask:hover{{ {样式({'背景':变量('dsw-alias-interactive-bg-hover')})} }}

{前缀}.rowOverdue{{ {样式({'背景':变量('dsw-alias-state-warn-tertiary')})} }}

{前缀}.rowOverdue:hover{{ {样式({'背景':变量('dsw-alias-state-warn-tertiary')})} }}

{前缀}.body{{ {样式({
    '显示':'flex','弹性':1,'弹性方向':'column','间距':f'3{像素}','最小宽度':'0',
})} }}

{前缀}.title{{ {样式({
    '字号':f'13{像素}','行高':f'18{像素}',
    '溢出换行':'anywhere','空白':'normal',
})} }}

{前缀}.openButton{{ {样式({
    '显示':'block','内边距':0,'边框':0,'背景':'none',
    '颜色':'inherit','字体':'inherit','文本对齐':'left','光标':'pointer',
})} }}

{前缀}.openButton::after{{ {样式({
    '内容':"''",'定位':'absolute','内嵌':0,'边框圆角':f'10{像素}',
})} }}

{前缀}.openButton:focus-visible{{ {样式({'轮廓':'none'})} }}

{前缀}.openButton:focus-visible::after{{ {样式({
    '轮廓':'2px solid var(--dsw-focus-ring-color, var(--dsw-alias-state-business-primary))',
    '轮廓偏移':f'-2{像素}',
})} }}

{前缀}.metadata,{前缀}.nextRun{{ {样式({
    '显示':'flex','弹性换行':'wrap','交叉轴对齐':'center','间距':f'4{像素}',
    '最小宽度':'0','颜色':变量('dsw-alias-label-tertiary'),
    '字号':f'10{像素}','行高':f'15{像素}',
})} }}

{前缀}.metadataOverdue{{ {样式({'颜色':变量('dsw-alias-state-warn-label')})} }}

{前缀}.nextRunRelative{{ {样式({'最小宽度':'0','溢出换行':'anywhere'})} }}

{前缀}.deleteButton{{ {样式({
    '定位':'relative','显示':'inline-flex','弹性':'none',
    '交叉轴对齐':'center','主轴对齐':'center',
    '宽度':f'20{像素}','高度':f'20{像素}','内边距':0,'边框':0,
    '边框圆角':f'6{像素}','背景':'none',
    '颜色':变量('dsw-alias-label-secondary'),'光标':'pointer',
})} }}

{前缀}.deleteButton:hover,{前缀}.deleteButton:focus-visible{{ {样式({
    '颜色':变量('dsw-alias-label-primary'),
    '背景':变量('dsw-alias-interactive-bg-hover'),
})} }}

{前缀}.deleteButton:disabled{{ {样式({'光标':'wait'})} }}

{前缀}.trigger[aria-expanded='true']{{ {样式({
    '背景':变量('dsw-alias-interactive-bg-hover'),
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'日程目录动作样式',
}]
