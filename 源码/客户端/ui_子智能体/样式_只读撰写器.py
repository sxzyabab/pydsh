'只读撰写器的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='subagent-readonly-composer'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.frame{{ {样式({
    '显示':'flex','交叉轴对齐':'center','主轴对齐':'center',
    '间距':f'8{像素}','外边距':f'0 24{像素} 20{像素}',
    '最小高度':f'54{像素}','内边距':f'10{像素} 16{像素}',
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l4)',
    '边框圆角':变量('dsw-radius-lg'),
    '背景':变量('dsw-alias-bg-layer-1'),
    '颜色':变量('dsw-alias-label-tertiary'),
    '字号':f'13{像素}','行高':f'20{像素}',
})} }}

{前缀}.frame strong{{ {样式({
    '颜色':变量('dsw-alias-label-primary'),
    '字重':510,
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'只读撰写器样式',
}]
