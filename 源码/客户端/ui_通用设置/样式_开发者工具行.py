'开发者工具行的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='developerTools'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.row{{ {样式({
    '显示':'flex','交叉轴对齐':'center','主轴对齐':'space-between',
    '间距':f'24{像素}','内边距':f'16{像素} 0',
    '下边框':f'0.5{像素} solid var(--dsw-alias-border-l2)',
})} }}

{前缀}.title{{ {样式({
    '字号':f'14{像素}','行高':f'20{像素}',
})} }}

{前缀}.description{{ {样式({
    '上外边距':f'4{像素}',
    '颜色':变量('dsw-alias-label-secondary'),
    '字号':f'12{像素}','行高':f'18{像素}',
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'开发者工具行样式',
}]
