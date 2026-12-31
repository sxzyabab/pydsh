'任务菜单的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='task-menu'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.root{{ {样式({'定位':'relative','显示':'inline-flex'})} }}

{前缀}.list{{ {样式({
    '盒模型':'border-box','内边距':f'4{像素}',
    '显示':'flex','弹性方向':'column','间距':0,
    '边框':0,'边框圆角':变量('dsw-radius-lg'),
    '背景':变量('dsw-specific-menu'),
    '背景滤镜':变量('dsw-menu-backdrop-filter'),
    变量('dsw-elevation-stroke-color'):'var(--dsw-alias-border-l1)',
    '盒阴影':变量('dsw-elevation-prominent'),
    变量('dsh-scrollbar-thumb'):'var(--dsw-alias-scrollbar-bg-l2)',
    变量('dsh-scrollbar-thumb-hover'):'var(--dsw-alias-scrollbar-hover-l2)',
    '层叠顺序':1100,'最小宽度':f'144{像素}','最大宽度':f'360{像素}',
})} }}

/* 位置由 Python 写进内联的锚点样式：position-anchor 加 anchor() 偏移，样式表不再写死上左 */

{前缀}.scrollable{{ {样式({
    '最大高度':'calc(100vh - 12px - max(12px, var(--dsh-frame-overlay-top, 12px)))',
})} }}

{前缀}.viewport{{ {样式({
    '显示':'flex','弹性方向':'column','最小高度':'0',
})} }}

{前缀}.scrollable .viewport{{ {样式({'垂直溢出':'auto'})} }}

{前缀}.header{{ {样式({
    '弹性':'none','内边距':f'5{像素}',
    '下边框':f'0.5{像素} solid var(--dsw-alias-border-l2)',
})} }}

{前缀}.itemWrap{{ {样式({'定位':'relative'})} }}

{前缀}.item{{ {样式({
    '显示':'flex','交叉轴对齐':'center','间距':f'6{像素}',
    '宽度':'100%','最小高度':f'34{像素}','内边距':f'6{像素} 8{像素}',
    '边框':'none','边框圆角':变量('dsw-radius-md'),
    '背景':'transparent','光标':'pointer',
    '字号':f'13{像素}','行高':f'20{像素}',
    '颜色':变量('dsw-alias-label-primary'),'文本对齐':'left',
})} }}

{前缀}.item:hover:not(:disabled){{ {样式({'背景':变量('dsw-alias-interactive-bg-hover')})} }}

{前缀}.item:focus-visible:not(:disabled){{ {样式({
    '背景':变量('dsw-alias-interactive-bg-hover'),'轮廓':'none',
})} }}

{前缀}.item:disabled{{ {样式({'不透明度':0.4,'光标':'not-allowed'})} }}

{前缀}.itemIcon{{ {样式({
    '显示':'inline-flex','弹性':'none',
    '宽度':f'14{像素}','高度':f'14{像素}',
    '交叉轴对齐':'center','主轴对齐':'center',
    '颜色':变量('dsw-alias-label-tertiary'),
})} }}

{前缀}.itemIcon svg,{前缀}.check{{ {样式({
    '宽度':f'14{像素}','高度':f'14{像素}',
})} }}

{前缀}.itemLabel{{ {样式({
    '弹性':1,'最小宽度':'0','溢出':'hidden',
    '文本溢出':'ellipsis','空白':'nowrap',
})} }}

{前缀}.check{{ {样式({
    '弹性':'none','颜色':变量('dsw-alias-label-primary'),
})} }}

{前缀}.selected{{ {样式({'背景':'transparent'})} }}

{前缀}.danger{{ {样式({'颜色':变量('dsw-alias-state-error-primary')})} }}

{前缀}.danger .itemIcon{{ {样式({'颜色':变量('dsw-alias-state-error-primary')})} }}

{前缀}.danger:hover:not(:disabled){{ {样式({
    '背景':变量('dsw-alias-interactive-bg-hover-danger'),
})} }}

{前缀}.danger:focus-visible:not(:disabled){{ {样式({
    '背景':变量('dsw-alias-interactive-bg-hover-danger'),'轮廓':'none',
})} }}

{前缀}.label{{ {样式({
    '内边距':f'6{像素} 8{像素}',
    '字号':f'11{像素}','行高':f'15{像素}',
    '颜色':变量('dsw-alias-label-tertiary'),
})} }}

{前缀}.separator{{ {样式({
    '高度':f'0.5{像素}','外边距':f'3{像素} 2{像素}',
    '背景':变量('dsw-alias-border-l2'),
})} }}

{前缀}.separator + .separator{{ {样式({'显示':'none'})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'日程任务菜单样式',
}]
