'查看者席位的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='viewer-seat'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.seat{{ {样式({
    '显示':'inline-flex','交叉轴对齐':'center','间距':f'4{像素}',
    '内边距':f'0 6{像素}','边框':'none','背景':'none',
    '颜色':变量('dsw-alias-label-tertiary'),
    '字体':'inherit','字号':f'12{像素}','空白':'nowrap',
})} }}

{前缀}.seat[aria-disabled='true']{{ {样式({
    '光标':'default','不透明度':0.65,
})} }}

{前缀}.value{{ {样式({
    '溢出':'hidden','文本溢出':'ellipsis',
})} }}

{前缀}.note{{ {样式({
    '字号':f'11{像素}','不透明度':0.85,
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'查看者席位样式',
}]
