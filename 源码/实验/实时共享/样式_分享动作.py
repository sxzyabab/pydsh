'分享动作按钮的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='ShareAction'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.trigger{{ {样式({
    '显示':'inline-flex','交叉轴对齐':'center','间距':f'4{像素}',
    '高度':f'24{像素}','内边距':f'0 8{像素}',
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l2)',
    '边框圆角':f'999{像素}','角形状':'round',
    '背景':变量('dsw-alias-bg-layer-1'),
    '颜色':变量('dsw-alias-label-primary'),
    '字体':'inherit','字号':f'12{像素}','光标':'pointer',
})} }}

@media (hover: hover){{
    {前缀}.trigger:hover{{ {样式({
        '背景':变量('dsw-alias-bg-layer-2'),
    })} }}
}}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'分享动作样式',
}]
