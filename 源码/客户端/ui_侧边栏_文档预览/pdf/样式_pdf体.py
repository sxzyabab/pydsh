'pdf体的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='pdf-body'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.body{{ {样式({
    '显示':'flex','弹性方向':'column','宽度':'100%',
    '最小高度':0,'水平溢出':'hidden',
    '字体族':'var(--dsw-font, sans-serif)','空白':'normal',
})} }}

{前缀}.page{{ {样式({
    '盒模型':'border-box','宽度':'100%','最小宽度':0,
    '内边距':f'12{像素}','水平溢出':'hidden',
})} }}

{前缀}.placeholder{{ {样式({
    '显示':'flex','交叉轴对齐':'center','主轴对齐':'center',
    '宽度':'100%','宽高比':'3 / 4',
})} }}

{前缀}.canvas{{ {样式({
    '显示':'block','宽度':'min(var(--pdf-page-width), 100%)',
    '最大宽度':'100%','高度':'auto','行向外边距':'auto',
})} }}

{前缀}.canvas[hidden]{{ {样式({'显示':'none'})} }}

{前缀}.status{{ {样式({
    '显示':'flex','间距':f'8{像素}','交叉轴对齐':'center',
    '内边距':f'10{像素}','颜色':变量('dsw-alias-label-secondary'),
    '字号':f'13{像素}','行高':1.5,
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'pdf面板样式',
}]
