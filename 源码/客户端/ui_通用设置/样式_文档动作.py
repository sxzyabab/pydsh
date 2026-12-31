'文档动作的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='documentAction'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.action{{ {样式({
    '显示':'flex','最小宽度':'0','交叉轴对齐':'center','间距':f'8{像素}',
})} }}

{前缀}.error{{ {样式({
    '最大宽度':f'180{像素}','溢出':'hidden',
    '颜色':变量('dsw-alias-state-error-primary'),
    '字号':f'12{像素}','行高':f'18{像素}',
    '文本溢出':'ellipsis','空白':'nowrap',
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'文档动作样式',
}]
