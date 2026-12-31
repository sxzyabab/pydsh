'查看者品牌行的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='viewer-brand'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.brand{{ {样式({
    '显示':'inline-flex','弹性方向':'column','主轴对齐':'center',
    '间距':0,'最小宽度':0,'最大宽度':'100%','高度':f'24{像素}',
    '颜色':变量('dsw-alias-label-primary'),
    '文本装饰':'none',
})} }}

@media (hover: hover){{
    {前缀}.brand:hover .wordmark{{ {样式({
        '文本装饰':'underline',
    })} }}
}}

{前缀}.top{{ {样式({
    '显示':'inline-flex','交叉轴对齐':'center','间距':f'6{像素}',
    '最小宽度':0,'最大宽度':'100%',
})} }}

{前缀}.wordmark{{ {样式({
    '弹性':'none','字号':f'12{像素}','字重':600,
    '行高':f'12{像素}','字间距':'0.01em',
})} }}

{前缀}.owner{{ {样式({
    '最大宽度':'100%','溢出':'hidden',
    '颜色':变量('dsw-alias-label-secondary'),
    '字号':f'10{像素}','字重':400,'行高':f'12{像素}',
    '文本溢出':'ellipsis','空白':'nowrap',
})} }}

{前缀}.version{{ {样式({
    '弹性':'none','内边距':f'0 4{像素}','边框圆角':f'3{像素}',
    '颜色':变量('dsw-alias-label-primary-inverted'),
    '背景':变量('dsw-alias-label-primary'),
    '字体族':变量('ds-font-family-code'),
    '字号':f'9{像素}','字重':500,'行高':f'12{像素}','空白':'nowrap',
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'查看者品牌样式',
}]
