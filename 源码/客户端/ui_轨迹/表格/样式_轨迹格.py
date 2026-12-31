'轨迹格的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='trajectory-cell'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
/* Trajectory step cell — 38px row: index · kind tag · text · optional message metrics · elapsed time. */
{前缀}.root{{ {样式({
    '显示':'flex','交叉轴对齐':'center','盒模型':'border-box',
    '高度':f'38{像素}','内边距':f'0 8{像素} 0 20{像素}','间距':f'24{像素}',
    '边框圆角':f'8{像素}',
    '边框':f'1{像素} solid var(--dsw-alias-border-l2)',
    '背景':变量('dsw-alias-bg-layer-3'),
    '最小宽度':'0',
})} }}

{前缀}.selected{{ {样式({
    '边框颜色':'transparent',
    '盒阴影':'inset 0 0 0 2px var(--dsw-alias-brand-primary-new-colorprimary-new-color)',
})} }}

{前缀}.index{{ {样式({
    '弹性':'none','宽度':f'24{像素}',
    '字体':变量('dsw-font-xs-13'),
    '颜色':变量('dsw-alias-label-tertiary'),
})} }}

{前缀}.tagSlot{{ {样式({
    '弹性':'none','宽度':f'80{像素}',
    '显示':'flex','交叉轴对齐':'center','最小宽度':'0',
})} }}

{前缀}.tag{{ {样式({
    '显示':'inline-flex','交叉轴对齐':'center','盒模型':'border-box',
    '高度':f'22{像素}','最大宽度':'100%','内边距':f'0 4{像素}',
    '边框圆角':f'6{像素}',
    '字体':变量('dsw-font-xs-strong-13'),
    '空白':'nowrap',
})} }}

{前缀}.tagSystem{{ {样式({
    '颜色':变量('dsw-alias-label-secondary'),
    '背景':变量('dsw-alias-bg-module-platform'),
})} }}

{前缀}.tagUser{{ {样式({
    '颜色':变量('dsw-alias-state-success-primary'),
    '背景':变量('dsw-alias-state-success-tertiary'),
})} }}

{前缀}.tagContext{{ {样式({
    '颜色':'color-mix(in srgb, var(--dsw-alias-state-success-primary) 68%, var(--dsw-alias-label-secondary))',
    '背景':变量('dsw-alias-state-success-tertiary'),
})} }}

{前缀}.tagMessage{{ {样式({
    '颜色':'color-mix(in srgb, var(--dsw-alias-brand-primary-new-colorprimary-new-color) 60%, var(--dsw-alias-state-error-secondary))',
    '背景':'color-mix(in srgb, color-mix(in srgb, var(--dsw-alias-brand-primary-new-colorprimary-new-color) 55%, var(--dsw-alias-state-error-secondary)) 15%, var(--dsw-alias-bg-layer-1))',
})} }}

{前缀}.tagTool{{ {样式({
    '颜色':变量('dsw-alias-state-warn-label'),
    '背景':变量('dsw-alias-state-warn-tertiary'),
})} }}

/* run_code sub-dispatch cells: business tint plus indent under parent Tool cell. */
{前缀}.tagSubtool{{ {样式({
    '颜色':'color-mix(in srgb, var(--dsw-alias-state-warn-label) 62%, var(--dsw-alias-label-tertiary))',
    '背景':'color-mix(in srgb, var(--dsw-alias-state-warn-tertiary) 58%, var(--dsw-alias-bg-layer-1))',
})} }}

{前缀}.root[data-kind='subtool']{{ {样式({'左内边距':f'28{像素}'})} }}

{前缀}.text{{ {样式({
    '弹性':'1 1 auto','最小宽度':'0','溢出':'hidden',
    '文本溢出':'ellipsis','空白':'nowrap',
    '字体':变量('dsw-font-xs-13'),
    '颜色':变量('dsw-alias-label-primary'),
})} }}

/* Same column geometry as TrajectoryTurnHeader: 4×71 + 3×12 = 320. */
{前缀}.trailing{{ {样式({
    '弹性':'none','显示':'flex','交叉轴对齐':'center','主轴对齐':'flex-end',
    '宽度':f'320{像素}','间距':f'12{像素}','最小宽度':'0',
})} }}

{前缀}.metric,{前缀}.time{{ {样式({
    '弹性':'none','宽度':f'71{像素}','文本对齐':'left',
    '字体':变量('dsw-font-xs-13'),
    '颜色':变量('dsw-alias-label-tertiary'),
    '空白':'nowrap',
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'轨迹格样式',
}]
