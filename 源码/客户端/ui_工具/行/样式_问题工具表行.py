'问题工具表行的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素,毫秒

__all__=['样式模块','所有样式']

样式模块='dsh-tool-question-row'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.panelButton{{ {样式({
    '弹性':'none','显示':'inline-flex','交叉轴对齐':'center','间距':f'4{像素}',
    '左外边距':f'8{像素}','内边距':f'0 10{像素}',
    '高度':'calc(22px + var(--dsh-content-font-delta, 0px))',
    '边框':'none','边框圆角':f'999{像素}','角形状':'round',
    '背景':变量('dsw-alias-button-floating-fill'),
    '颜色':变量('dsw-alias-label-primary'),
    '字体族':'inherit',
    '字号':'calc(var(--dsh-content-font-size-secondary, 13px) - 1px)',
    '行高':1,'空白':'nowrap','光标':'pointer',
    '过渡':f'background {100*毫秒} ease',
})} }}

{前缀}.panelButton svg{{ {样式({
    '宽度':f'13{像素}','高度':f'13{像素}',
})} }}

{前缀}.panelButton:hover{{ {样式({
    '背景':变量('dsw-alias-button-floating-hover'),
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'dsh-tool-question-row',
}]
