'标签的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='tag'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.tag{{ {样式({
    '显示':'inline-flex','交叉轴对齐':'center',
    '边框圆角':f'999{像素}','角形状':'round',
    '内边距':f'1{像素} 8{像素}',
    '字号':f'11{像素}','行高':f'17{像素}','字重':500,
    '空白':'nowrap',
})} }}

{前缀}.tag[data-tone='outline']{{ {样式({
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l4)',
    '颜色':变量('dsw-alias-label-tertiary'),
})} }}

{前缀}.tag[data-tone='solid']{{ {样式({
    '背景':变量('dsw-alias-label-primary'),
    '颜色':变量('dsw-alias-bg-layer-3'),
})} }}

{前缀}.tag[data-tone='neutral']{{ {样式({
    '背景':变量('dsw-alias-bg-module-platform'),
    '颜色':变量('dsw-alias-label-secondary'),
})} }}

{前缀}.tag[data-tone='quiet']{{ {样式({
    '颜色':变量('dsw-alias-label-tertiary'),
})} }}

{前缀}.tag[data-tone='success']{{ {样式({
    '背景':'color-mix(in srgb, var(--dsw-alias-state-success-primary) 10%, transparent)',
    '颜色':变量('dsw-alias-state-success-primary'),
})} }}

{前缀}.tag[data-tone='info']{{ {样式({
    '背景':'color-mix(in srgb, var(--dsw-alias-state-business-primary) 10%, transparent)',
    '颜色':变量('dsw-alias-state-business-primary'),
})} }}

{前缀}.tag[data-tone='warning']{{ {样式({
    '背景':'color-mix(in srgb, var(--dsw-alias-state-warn-primary) 12%, transparent)',
    '颜色':变量('dsw-alias-state-warn-primary'),
})} }}

{前缀}.tag[data-tone='danger']{{ {样式({
    '背景':'color-mix(in srgb, var(--dsw-alias-state-error-primary) 10%, transparent)',
    '颜色':变量('dsw-alias-state-error-primary'),
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'标签样式',
}]
