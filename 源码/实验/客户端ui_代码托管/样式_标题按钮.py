'标题按钮的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='forge-header'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.trigger{{ {样式({
    '定位':'relative','弹性':'none','宽度':f'28{像素}','内边距':0,
    '颜色':变量('dsw-alias-label-secondary'),
})} }}

{前缀}.trigger[aria-pressed='true']{{ {样式({
    '颜色':变量('dsw-alias-label-primary'),
    '背景':变量('dsw-alias-interactive-bg-active'),
})} }}

@media (hover: hover){{
    {前缀}.trigger[aria-pressed='true']:hover:not(:disabled){{ {样式({
        '颜色':变量('dsw-alias-label-primary'),
        '背景':变量('dsw-alias-interactive-bg-active'),
    })} }}
}}

{前缀}.dot{{ {样式({
    '定位':'absolute','上':f'6{像素}','右':f'6{像素}',
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'标题按钮样式',
}]
