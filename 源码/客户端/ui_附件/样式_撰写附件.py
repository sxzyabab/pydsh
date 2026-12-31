'撰写附件的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='attachment-composer'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.rail{{ {样式({
    '最小宽度':0,'内边距':f'2{像素} 10{像素} 0',
    '下外边距':f'-6{像素}',
})} }}

{前缀}.imageItem{{ {样式({
    '定位':'relative','宽度':f'64{像素}','高度':f'64{像素}',
})} }}

{前缀}.thumbnail{{ {样式({
    '宽度':f'64{像素}','高度':f'64{像素}','内边距':0,'溢出':'hidden',
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l2-darkmode-thin)',
    '边框圆角':变量('dsw-radius-xl'),
    '背景':变量('dsw-alias-interactive-bg-hover'),
    '光标':'zoom-in',
})} }}

{前缀}.thumbnail img{{ {样式({
    '显示':'block','宽度':'100%','高度':'100%','对象适应':'cover',
})} }}

{前缀}.remove{{ {样式({
    '定位':'absolute','上':f'4{像素}','右':f'4{像素}','层叠顺序':1,
    '显示':'grid','项目简写对齐':'center',
    '宽度':f'18{像素}','高度':f'18{像素}','内边距':0,
    '边框':'none','边框圆角':'50%','角形状':'round',
    '背景':变量('dsw-alias-button-contrast-fill'),
    '颜色':变量('dsw-alias-label-primary-inverted'),
    '光标':'pointer','不透明度':0,
    '过渡':'opacity 0.2s ease-in-out',
})} }}

{前缀}.imageItem:hover {前缀}.remove,{前缀}.remove:focus-visible{{ {样式({
    '不透明度':1,
})} }}

@media (pointer: coarse){{
    {前缀}.remove{{ {样式({'不透明度':1})} }}
}}

@media (prefers-reduced-motion: reduce){{
    {前缀}.remove{{ {样式({'过渡':'none'})} }}
}}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'dsh-attachment-composer',
}]
