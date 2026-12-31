'会话列表的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='forge-session-list'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.icon{{ {样式({
    '定位':'relative','显示':'inline-flex','弹性':'none',
    '交叉轴对齐':'center','主轴对齐':'center','高度':f'20{像素}',
    '颜色':变量('dsw-alias-label-tertiary'),
})} }}

{前缀}.dot{{ {样式({
    '定位':'absolute','右':f'-2{像素}','下':f'3{像素}',
    '宽度':f'6{像素}','高度':f'6{像素}',
    '边框圆角':'50%','角形状':'round',
    '盒阴影':f'0 0 0 1.5{像素} var(--dsw-specific-sidebar-fill)',
})} }}

{前缀}.dot[data-checks='failure']{{ {样式({
    '背景':变量('dsw-alias-state-error-primary'),
})} }}

{前缀}.dot[data-checks='pending']{{ {样式({
    '背景':变量('dsw-alias-state-warn-primary'),
})} }}

{前缀}.dot[data-checks='success']{{ {样式({
    '背景':变量('dsw-alias-state-success-primary'),
})} }}

{前缀}.hover{{ {样式({
    '显示':'flex','弹性方向':'column','间距':f'8{像素}',
})} }}

{前缀}.hoverItem{{ {样式({
    '显示':'flex','交叉轴对齐':'flex-start','间距':f'8{像素}',
    '最小宽度':0,
})} }}

{前缀}.hoverIcon{{ {样式({
    '显示':'inline-flex','弹性':'none','交叉轴对齐':'center',
    '高度':f'16{像素}','颜色':'#ADB2B8',
})} }}

{前缀}.hoverIcon[data-tone='merged']{{ {样式({
    '颜色':变量('dsw-static-violet-400'),
})} }}

{前缀}.hoverIcon[data-tone='closed']{{ {样式({
    '颜色':变量('dsw-static-red-400'),
})} }}

{前缀}.hoverBody{{ {样式({
    '显示':'flex','弹性方向':'column','最小宽度':0,
})} }}

{前缀}.hoverBranch,
{前缀}.hoverTitle{{ {样式({
    '溢出':'hidden','颜色':'#FFFFFF',
    '字号':f'12{像素}','行高':f'16{像素}',
    '文本溢出':'ellipsis','空白':'nowrap',
})} }}

{前缀}.hoverBranch{{ {样式({
    '字体族':变量('ds-font-family-code'),
})} }}

{前缀}.hoverNote,
{前缀}.hoverMore{{ {样式({
    '颜色':'#ADB2B8','字号':f'12{像素}','行高':f'16{像素}',
})} }}

{前缀}.hoverSeparator{{ {样式({'外边距':f'0 4{像素}'})} }}

{前缀}.hoverNote [data-checks='failure']{{ {样式({
    '颜色':变量('dsw-static-red-400'),
})} }}

{前缀}.visuallyHidden{{ {样式({
    '定位':'absolute','宽度':f'1{像素}','高度':f'1{像素}',
    '溢出':'hidden','裁剪路径':'inset(50%)','空白':'nowrap',
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'会话列表样式',
}]
