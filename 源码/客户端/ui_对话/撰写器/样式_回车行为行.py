'回车行为行的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='enter-behavior-row'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.row{{ {样式({
    '显示':'flex','交叉轴对齐':'center','间距':f'8{像素}',
    '内边距':f'16{像素} 0',
    '下边框':f'0.5{像素} solid var(--dsw-alias-border-l2)',
})} }}

{前缀}.rowText{{ {样式({
    '弹性':1,'最小宽度':0,'显示':'flex','弹性方向':'column',
    '间距':f'4{像素}','右内边距':f'48{像素}',
})} }}

{前缀}.title{{ {样式({
    '字号':f'14{像素}','字重':400,'行高':f'22{像素}',
    '颜色':变量('dsw-alias-label-primary'),
})} }}

{前缀}.desc{{ {样式({
    '字号':f'12{像素}','字重':400,'行高':f'18{像素}',
    '颜色':变量('dsw-alias-label-tertiary'),
})} }}

{前缀}.selector{{ {样式({
    '显示':'inline-flex','交叉轴对齐':'center','间距':f'12{像素}',
    '高度':f'36{像素}','内边距':f'0 14{像素}',
    '边框':'none','边框圆角':变量('dsw-radius-md'),
    '背景':变量('dsw-alias-bg-module-platform'),
    '字体':'inherit','字号':f'14{像素}','行高':f'22{像素}',
    '颜色':变量('dsw-alias-label-primary'),'光标':'pointer',
})} }}

{前缀}.selector:hover{{ {样式({
    '背景':变量('dsw-alias-interactive-bg-hover'),
})} }}

{前缀}.chevron{{ {样式({'弹性':'none'})} }}

/* 菜单列贴着选择钮展开，整份位置由 Python 写进内联样式 */
{前缀}.menu{{ {样式({
    '盒模型':'border-box','显示':'flex','弹性方向':'column','间距':0,
    '最小宽度':f'144{像素}','内边距':f'4{像素}',
    '边框圆角':变量('dsw-radius-lg'),
    '背景':变量('dsw-specific-menu'),
    '盒阴影':变量('dsw-elevation-prominent'),
})} }}

{前缀}.menuItem{{ {样式({
    '宽度':'100%','高度':'auto','最小高度':f'34{像素}',
    '内边距':f'6{像素} 8{像素}','边框':0,
    '主轴对齐':'flex-start','交叉轴对齐':'center',
    '边框圆角':变量('dsw-radius-md'),
    '背景':'transparent','颜色':变量('dsw-alias-label-primary'),
    '字体':'inherit','字号':f'13{像素}','行高':f'20{像素}',
    '光标':'pointer','显示':'flex','文本对齐':'left',
})} }}

{前缀}.menuItem[aria-checked='true']{{ {样式({
    '背景':变量('dsw-alias-interactive-bg-active'),
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'回车行为行样式',
}]
